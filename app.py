"""
Sasta Bazar - Skincare E-commerce Web Shop
Run: python app.py
"""

import os
import sqlite3
import secrets
from functools import wraps
from contextlib import contextmanager
from flask import Flask, request, jsonify, render_template, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

from datetime import timedelta

app = Flask(__name__)
app.config.from_object('config')
app.secret_key = app.config.get('SECRET_KEY', secrets.token_hex(32))
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'sastabazar.db')


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS store_settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                slug TEXT UNIQUE NOT NULL,
                image_url TEXT
            );
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                slug TEXT UNIQUE NOT NULL,
                description TEXT,
                price REAL NOT NULL,
                compare_at_price REAL,
                image_url TEXT,
                images TEXT,
                category_id INTEGER,
                stock INTEGER DEFAULT 0,
                featured INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_number TEXT UNIQUE NOT NULL,
                customer_name TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                customer_phone TEXT,
                shipping_address TEXT NOT NULL,
                subtotal REAL NOT NULL,
                shipping REAL DEFAULT 0,
                tax REAL DEFAULT 0,
                total REAL NOT NULL,
                status TEXT DEFAULT 'pending',
                payment_method TEXT,
                payment_id TEXT,
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                price REAL NOT NULL,
                quantity INTEGER NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id)
            );
            CREATE TABLE IF NOT EXISTS admin_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        ''')
        # Default store settings
        defaults = [
            ('store_name', 'Sasta Bazar'),
            ('tagline', 'Affordable Skincare for Everyone'),
            ('currency', 'PKR'),
            ('currency_symbol', 'Rs.'),
            ('support_email', 'support@sastabazar.com'),
            ('support_phone', '+92 300 1234567'),
            ('shipping_fee', '150'),
            ('tax_rate', '0'),
            ('stripe_enabled', 'false'),
            ('cod_enabled', 'true'),
            ('header_extra_links', ''),
            ('footer_copyright', ''),
            ('footer_extra', ''),
            ('easypaisa_number', '0300-0000000'),
            ('jazzcash_number', '0300-0000000'),
        ]
        for k, v in defaults:
            conn.execute('INSERT OR IGNORE INTO store_settings (key, value) VALUES (?, ?)', (k, v))
        # Migrate existing DBs - add new columns if missing
        try:
            conn.execute('ALTER TABLE categories ADD COLUMN image_url TEXT')
        except Exception:
            pass
        try:
            conn.execute('ALTER TABLE products ADD COLUMN images TEXT')
        except Exception:
            pass
        # Default admin
        conn.execute(
            'INSERT OR IGNORE INTO admin_users (username, password_hash) VALUES (?, ?)',
            ('admin', generate_password_hash('admin123'))
        )
        # Sample categories
        conn.execute(
            "INSERT OR IGNORE INTO categories (id, name, slug) VALUES (1, 'Cleansers', 'cleansers')"
        )
        conn.execute(
            "INSERT OR IGNORE INTO categories (id, name, slug) VALUES (2, 'Moisturizers', 'moisturizers')"
        )
        conn.execute(
            "INSERT OR IGNORE INTO categories (id, name, slug) VALUES (3, 'Serums', 'serums')"
        )
        conn.execute(
            "INSERT OR IGNORE INTO categories (id, name, slug) VALUES (4, 'Face Masks', 'face-masks')"
        )
        conn.execute(
            "INSERT OR IGNORE INTO categories (id, name, slug) VALUES (5, 'Sunscreen', 'sunscreen')"
        )
        # Sample skincare products (using placeholder images)
        cur = conn.execute('SELECT COUNT(*) FROM products')
        if cur.fetchone()[0] == 0:
            base_img = 'https://images.unsplash.com/photo-1556228720-195a672e8a03?w=400&h=400&fit=crop'  # skincare placeholder
            products = [
                ('Vitamin C Glow Serum', 'vitamin-c-serum', 'Brightens skin and reduces dark spots. Rich in antioxidants.', 899, 1199, base_img, 3, 50, 1),
                ('Hydrating Face Cleanser', 'hydrating-cleanser', 'Gentle cleanser for all skin types. Removes impurities without stripping moisture.', 499, 649, base_img, 1, 80, 1),
                ('Aloe Vera Moisturizer', 'aloe-moisturizer', 'Soothing moisturizer with aloe vera. Perfect for sensitive skin.', 649, None, base_img, 2, 60, 1),
                ('Clay Detox Mask', 'clay-detox-mask', 'Deep cleansing clay mask. Purifies pores and controls oil.', 549, 699, base_img, 4, 45, 0),
                ('SPF 50 Sunscreen', 'spf50-sunscreen', 'Broad spectrum protection. Lightweight, non-greasy formula.', 799, 999, base_img, 5, 70, 1),
                ('Niacinamide Serum', 'niacinamide-serum', 'Minimizes pores and evens skin tone. Oil-free formula.', 749, None, base_img, 3, 55, 0),
                ('Tea Tree Face Wash', 'tea-tree-facewash', 'Antibacterial face wash for acne-prone skin.', 399, 499, base_img, 1, 90, 0),
                ('Rose Water Toner', 'rose-water-toner', 'Refreshing toner that balances pH and hydrates.', 349, None, base_img, 1, 100, 0),
            ]
            for p in products:
                conn.execute(
                    '''INSERT INTO products (name, slug, description, price, compare_at_price, image_url, category_id, stock, featured)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                    p
                )


def get_setting(key, default=''):
    with get_db() as conn:
        row = conn.execute('SELECT value FROM store_settings WHERE key = ?', (key,)).fetchone()
        return row['value'] if row else default


def get_all_settings():
    with get_db() as conn:
        rows = conn.execute('SELECT key, value FROM store_settings').fetchall()
        return {r['key']: r['value'] for r in rows}


@app.context_processor
def inject_settings():
    from datetime import datetime
    with get_db() as conn:
        cats = conn.execute('SELECT * FROM categories ORDER BY name').fetchall()
        nav_categories = [dict(c) for c in cats]
        rows = conn.execute('SELECT key, value FROM store_settings').fetchall()
        all_settings = {r['key']: r['value'] for r in rows}
    return {'settings': all_settings, 'current_year': datetime.now().year, 'nav_categories': nav_categories}


def require_admin(f):
    @wraps(f)
    def inner(*args, **kwargs):
        if not session.get('admin_logged_in'):
            if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'error': 'Unauthorized'}), 401
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return inner


# ============ PUBLIC ROUTES ============

@app.route('/')
def index():
    with get_db() as conn:
        featured = conn.execute(
            'SELECT * FROM products WHERE featured = 1 AND stock > 0 ORDER BY created_at DESC LIMIT 8'
        ).fetchall()
        categories = conn.execute('SELECT * FROM categories ORDER BY name').fetchall()
    settings = get_all_settings()
    return render_template('index.html', products=[dict(r) for r in featured],
                          categories=[dict(c) for c in categories], settings=settings)


@app.route('/products')
def products():
    category = request.args.get('category', '')
    search = request.args.get('q', '').strip()
    with get_db() as conn:
        if category:
            cat = conn.execute('SELECT id FROM categories WHERE slug = ?', (category,)).fetchone()
            if cat:
                prods = conn.execute(
                    'SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.category_id = ? AND p.stock > 0 ORDER BY p.name',
                    (cat['id'],)
                ).fetchall()
            else:
                prods = conn.execute(
                    'SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.stock > 0 ORDER BY p.name'
                ).fetchall()
        elif search:
            prods = conn.execute(
                '''SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id
                   WHERE p.stock > 0 AND (LOWER(p.name) LIKE ? OR LOWER(p.description) LIKE ?) ORDER BY p.name''',
                (f'%{search.lower()}%', f'%{search.lower()}%')
            ).fetchall()
        else:
            prods = conn.execute(
                'SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.stock > 0 ORDER BY p.featured DESC, p.name'
            ).fetchall()
        categories = conn.execute('SELECT * FROM categories ORDER BY name').fetchall()
    settings = get_all_settings()
    return render_template('products.html', products=[dict(r) for r in prods],
                          categories=[dict(c) for c in categories], settings=settings,
                          current_category=category, search=search)


@app.route('/product/<slug>')
def product_detail(slug):
    with get_db() as conn:
        product = conn.execute(
            'SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.slug = ?',
            (slug,)
        ).fetchone()
    if not product:
        flash('Product not found.', 'error')
        return redirect(url_for('products'))
    settings = get_all_settings()
    return render_template('product_detail.html', product=dict(product), settings=settings)


@app.route('/cart')
def cart():
    settings = get_all_settings()
    return render_template('cart.html', settings=settings)


@app.route('/checkout')
def checkout():
    settings = get_all_settings()
    return render_template('checkout.html', settings=settings)


@app.route('/order-success/<order_number>')
def order_success(order_number):
    with get_db() as conn:
        order = conn.execute('SELECT * FROM orders WHERE order_number = ?', (order_number,)).fetchone()
    if not order:
        flash('Order not found.', 'error')
        return redirect(url_for('index'))
    items = []
    with get_db() as conn:
        items = conn.execute('SELECT * FROM order_items WHERE order_id = ?', (order['id'],)).fetchall()
    settings = get_all_settings()
    return render_template('order_success.html', order=dict(order), items=[dict(i) for i in items], settings=settings)


# ============ API ROUTES ============

@app.route('/api/products')
def api_products():
    with get_db() as conn:
        prods = conn.execute(
            'SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.stock > 0 ORDER BY p.name'
        ).fetchall()
    return jsonify([dict(r) for r in prods])


@app.route('/api/product/<slug>')
def api_product(slug):
    with get_db() as conn:
        p = conn.execute(
            'SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.slug = ?',
            (slug,)
        ).fetchone()
    if not p:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(dict(p))


@app.route('/api/categories')
def api_categories():
    with get_db() as conn:
        cats = conn.execute('SELECT * FROM categories ORDER BY name').fetchall()
    return jsonify([dict(c) for c in cats])


@app.route('/api/settings')
def api_settings():
    return jsonify(get_all_settings())


@app.route('/api/create-order', methods=['POST'])
def create_order():
    data = request.get_json() or {}
    items = data.get('items', [])
    customer = data.get('customer', {})
    payment_method = data.get('payment_method', 'cod')
    notes = (data.get('notes') or '').strip()

    if not items:
        return jsonify({'error': 'Cart is empty'}), 400
    name = (customer.get('name') or '').strip()
    email = (customer.get('email') or '').strip()
    address = (customer.get('address') or '').strip()
    phone = (customer.get('phone') or '').strip()

    if not name or not email or not address:
        return jsonify({'error': 'Name, email, and address are required'}), 400

    settings = get_all_settings()
    shipping_fee = float(settings.get('shipping_fee', 150))
    tax_rate = float(settings.get('tax_rate', 0)) / 100

    subtotal = 0
    order_items_data = []
    with get_db() as conn:
        for it in items:
            pid = it.get('id') or it.get('product_id')
            qty = int(it.get('quantity', 1))
            if not pid or qty < 1:
                continue
            prod = conn.execute('SELECT * FROM products WHERE id = ? AND stock >= ?', (pid, qty)).fetchone()
            if not prod:
                return jsonify({'error': f'Product unavailable or insufficient stock: {it.get("name", pid)}'}), 400
            line_total = prod['price'] * qty
            subtotal += line_total
            order_items_data.append({
                'product_id': prod['id'],
                'product_name': prod['name'],
                'price': prod['price'],
                'quantity': qty
            })

    if not order_items_data:
        return jsonify({'error': 'No valid items in cart'}), 400

    tax = subtotal * tax_rate
    total = subtotal + shipping_fee + tax
    order_number = f"SB{secrets.token_hex(4).upper()}"

    with get_db() as conn:
        conn.execute(
            '''INSERT INTO orders (order_number, customer_name, customer_email, customer_phone, shipping_address,
               subtotal, shipping, tax, total, status, payment_method, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (order_number, name, email, phone, address, subtotal, shipping_fee, tax, total, 'pending', payment_method, notes)
        )
        oid = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        for it in order_items_data:
            conn.execute(
                'INSERT INTO order_items (order_id, product_id, product_name, price, quantity) VALUES (?, ?, ?, ?, ?)',
                (oid, it['product_id'], it['product_name'], it['price'], it['quantity'])
            )
            conn.execute('UPDATE products SET stock = stock - ? WHERE id = ?', (it['quantity'], it['product_id']))

    return jsonify({'success': True, 'order_number': order_number, 'order_id': oid})


@app.route('/api/create-payment-intent', methods=['POST'])
def create_payment_intent():
    """Stripe PaymentIntent for card payments"""
    try:
        import stripe
    except ImportError:
        return jsonify({'error': 'Stripe not configured'}), 503

    settings = get_all_settings()
    if settings.get('stripe_enabled') != 'true':
        return jsonify({'error': 'Stripe payments not enabled'}), 400

    data = request.get_json() or {}
    amount = int(data.get('amount', 0))  # in smallest currency unit
    if amount < 50:  # Stripe minimum
        return jsonify({'error': 'Invalid amount'}), 400

    stripe.api_key = app.config.get('STRIPE_SECRET_KEY')
    try:
        intent = stripe.PaymentIntent.create(
            amount=amount,
            currency='pkr',  # Stripe uses lowercase
            metadata={'order_number': data.get('order_number', '')}
        )
        return jsonify({'clientSecret': intent.client_secret})
    except Exception as e:
        return jsonify({'error': str(e)}), 400


# ============ ADMIN ROUTES ============

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''
        with get_db() as conn:
            user = conn.execute('SELECT * FROM admin_users WHERE username = ?', (username,)).fetchone()
        if user and check_password_hash(user['password_hash'], password):
            session.permanent = True
            session['admin_logged_in'] = True
            session['admin_user'] = user['username']
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials.', 'error')
    return render_template('admin/login.html')


@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('index'))


@app.route('/admin')
@require_admin
def admin_dashboard():
    with get_db() as conn:
        order_count = conn.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
        product_count = conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]
        recent_orders = conn.execute(
            'SELECT * FROM orders ORDER BY created_at DESC LIMIT 10'
        ).fetchall()
    settings = get_all_settings()
    return render_template('admin/dashboard.html', order_count=order_count, product_count=product_count,
                          recent_orders=[dict(r) for r in recent_orders], settings=settings)


@app.route('/admin/products')
@require_admin
def admin_products():
    with get_db() as conn:
        prods = conn.execute(
            'SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id ORDER BY p.name'
        ).fetchall()
        categories = conn.execute('SELECT * FROM categories ORDER BY name').fetchall()
    settings = get_all_settings()
    return render_template('admin/products.html', products=[dict(r) for r in prods],
                          categories=[dict(c) for c in categories], settings=settings)


@app.route('/admin/orders')
@require_admin
def admin_orders():
    with get_db() as conn:
        orders = conn.execute('SELECT * FROM orders ORDER BY created_at DESC').fetchall()
    settings = get_all_settings()
    return render_template('admin/orders.html', orders=[dict(r) for r in orders], settings=settings)


@app.route('/admin/settings')
@require_admin
def admin_settings():
    settings = get_all_settings()
    return render_template('admin/settings.html', settings=settings)


@app.route('/admin/api/settings', methods=['GET', 'POST'])
@require_admin
def admin_api_settings():
    if request.method == 'POST':
        data = request.get_json(silent=True) or (request.form.to_dict() if request.form else {})
        # Handle checkbox values from form
        if 'cod_enabled' not in data:
            data['cod_enabled'] = 'false'
        if 'stripe_enabled' not in data:
            data['stripe_enabled'] = 'false'
        with get_db() as conn:
            for key in ['store_name', 'tagline', 'currency', 'currency_symbol', 'support_email', 'support_phone',
                        'shipping_fee', 'tax_rate', 'stripe_enabled', 'cod_enabled', 'stripe_public_key',
                        'easypaisa_number', 'jazzcash_number',
                        'header_extra_links', 'footer_copyright', 'footer_extra']:
                if key in data:
                    val = data[key]
                    if isinstance(val, bool):
                        val = 'true' if val else 'false'
                    conn.execute('INSERT OR REPLACE INTO store_settings (key, value) VALUES (?, ?)',
                                 (key, str(val)))
        return jsonify({'success': True})
    return jsonify(get_all_settings())


@app.route('/admin/api/products', methods=['GET', 'POST'])
@require_admin
def admin_api_products():
    if request.method == 'POST':
        data = request.get_json() or request.form or {}
        name = (data.get('name') or '').strip()
        try:
            price = float(data.get('price', 0))
            compare_at = data.get('compare_at_price')
            compare_at = float(compare_at) if compare_at else None
            stock = int(data.get('stock', 0))
            category_id = data.get('category_id')
            category_id = int(category_id) if category_id else None
        except (ValueError, TypeError):
            return jsonify({'error': 'Invalid numeric value for price, stock, or category'}), 400
        slug = (data.get('slug') or name.lower().replace(' ', '-').replace("'", ''))[:80]
        description = data.get('description', '')
        featured = 1 if data.get('featured') in (True, 1, '1', 'on') else 0
        image_url = data.get('image_url', '')
        images = data.get('images', '')

        if not name or price < 0:
            return jsonify({'error': 'Name and valid price required'}), 400

        with get_db() as conn:
            conn.execute(
                '''INSERT INTO products (name, slug, description, price, compare_at_price, image_url, images, category_id, stock, featured)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (name, slug, description, price, compare_at, image_url, images, category_id, stock, featured)
            )
            pid = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        return jsonify({'success': True, 'id': pid})
    with get_db() as conn:
        prods = conn.execute('SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id').fetchall()
    return jsonify([dict(r) for r in prods])


@app.route('/admin/api/products/<int:pid>', methods=['PUT', 'DELETE'])
@require_admin
def admin_api_product(pid):
    if request.method == 'DELETE':
        with get_db() as conn:
            conn.execute('DELETE FROM products WHERE id = ?', (pid,))
        return jsonify({'success': True})

    with get_db() as conn:
        data = request.get_json() or {}
        name = (data.get('name') or '').strip() or None
        slug = data.get('slug') or None
        description = data.get('description')
        price = data.get('price')
        compare_at = data.get('compare_at_price')
        category_id = data.get('category_id')
        stock = data.get('stock')
        featured = data.get('featured')
        image_url = data.get('image_url')

        updates = []
        params = []
        if name is not None:
            updates.append('name = ?')
            params.append(name)
        if slug is not None:
            updates.append('slug = ?')
            params.append(slug)
        if description is not None:
            updates.append('description = ?')
            params.append(description)
        if price is not None:
            updates.append('price = ?')
            params.append(float(price))
        if compare_at is not None:
            updates.append('compare_at_price = ?')
            params.append(float(compare_at) if compare_at else None)
        if category_id is not None:
            updates.append('category_id = ?')
            params.append(int(category_id) if category_id else None)
        if stock is not None:
            updates.append('stock = ?')
            params.append(int(stock))
        if featured is not None:
            updates.append('featured = ?')
            params.append(1 if featured in (True, 1, '1', 'on') else 0)
        if image_url is not None:
            updates.append('image_url = ?')
            params.append(image_url)
        images = data.get('images')
        if images is not None:
            updates.append('images = ?')
            params.append(images)

        if updates:
            params.append(pid)
            conn.execute(f"UPDATE products SET {', '.join(updates)} WHERE id = ?", params)
    return jsonify({'success': True})


@app.route('/admin/api/categories', methods=['GET', 'POST'])
@require_admin
def admin_api_categories():
    if request.method == 'POST':
        data = request.get_json() or request.form or {}
        name = (data.get('name') or '').strip()
        slug = (data.get('slug') or name.lower().replace(' ', '-').replace("'", ''))[:80]
        image_url = (data.get('image_url') or '').strip()
        if not name:
            return jsonify({'error': 'Name required'}), 400
        with get_db() as conn:
            conn.execute('INSERT INTO categories (name, slug, image_url) VALUES (?, ?, ?)', (name, slug, image_url))
            cid = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        return jsonify({'success': True, 'id': cid})
    with get_db() as conn:
        cats = conn.execute('SELECT * FROM categories ORDER BY name').fetchall()
    return jsonify([dict(r) for r in cats])


@app.route('/admin/api/categories/<int:cid>', methods=['PUT', 'DELETE'])
@require_admin
def admin_api_category(cid):
    if request.method == 'DELETE':
        with get_db() as conn:
            conn.execute('UPDATE products SET category_id = NULL WHERE category_id = ?', (cid,))
            conn.execute('DELETE FROM categories WHERE id = ?', (cid,))
        return jsonify({'success': True})

    with get_db() as conn:
        data = request.get_json() or {}
        name = (data.get('name') or '').strip()
        slug = (data.get('slug') or '').strip() or (name.lower().replace(' ', '-').replace("'", '')[:80] if name else None)
        image_url = data.get('image_url')
        if name:
            conn.execute('UPDATE categories SET name = ?, slug = ?, image_url = ? WHERE id = ?',
                         (name, slug, image_url, cid))
    return jsonify({'success': True})


@app.route('/admin/api/orders/<int:oid>/status', methods=['PUT'])
@require_admin
def admin_api_order_status(oid):
    data = request.get_json() or {}
    status = (data.get('status') or '').strip()
    if status not in ('pending', 'processing', 'shipped', 'delivered', 'cancelled'):
        return jsonify({'error': 'Invalid status'}), 400
    with get_db() as conn:
        conn.execute('UPDATE orders SET status = ? WHERE id = ?', (status, oid))
    return jsonify({'success': True})


@app.route('/admin/categories', methods=['GET'])
@require_admin
def admin_categories():
    with get_db() as conn:
        categories = conn.execute(
            'SELECT c.*, (SELECT COUNT(*) FROM products WHERE category_id = c.id) as product_count FROM categories c ORDER BY name'
        ).fetchall()
    settings = get_all_settings()
    return render_template('admin/categories.html', categories=[dict(r) for r in categories], settings=settings)




@app.route('/admin/api/products/import-csv', methods=['POST'])
@require_admin
def admin_import_csv():
    import csv, io
    file = request.files.get('csv_file')
    if not file:
        return jsonify({'error': 'No file uploaded'}), 400
    try:
        stream = io.StringIO(file.stream.read().decode('utf-8-sig'), newline=None)
        reader = csv.DictReader(stream)
        reader.fieldnames = [h.strip().lower().replace(' ', '_') for h in (reader.fieldnames or [])]
        if 'name' not in reader.fieldnames or 'price' not in reader.fieldnames:
            return jsonify({'error': 'CSV must have columns: name, price. Got: ' + str(reader.fieldnames)}), 400
        imported = 0
        errors = []
        with get_db() as conn:
            cats = {r['name'].lower(): r['id'] for r in conn.execute('SELECT id, name FROM categories').fetchall()}
            for i, row in enumerate(reader, start=2):
                try:
                    name = (row.get('name') or '').strip()
                    if not name:
                        continue
                    price = float(row.get('price') or 0)
                    compare_raw = (row.get('compare_at_price') or row.get('compare_price') or '').strip()
                    compare_at = float(compare_raw) if compare_raw else None
                    description = (row.get('description') or '').strip()
                    stock = int(row.get('stock') or 0)
                    featured = 1 if str(row.get('featured') or '').strip().lower() in ('1','yes','true') else 0
                    image_url = (row.get('image_url') or row.get('image') or '').strip()
                    images = (row.get('images') or '').strip()
                    cat_name = (row.get('category') or row.get('category_name') or '').strip().lower()
                    category_id = cats.get(cat_name)
                    slug = name.lower().replace(' ', '-').replace("'", '')[:80]
                    base_slug = slug
                    suffix = 1
                    while conn.execute('SELECT id FROM products WHERE slug = ?', (slug,)).fetchone():
                        slug = base_slug + '-' + str(suffix)
                        suffix += 1
                    sql = ('INSERT INTO products '
                           '(name, slug, description, price, compare_at_price, image_url, images, category_id, stock, featured) '
                           'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)')
                    conn.execute(sql, (name, slug, description, price, compare_at, image_url, images, category_id, stock, featured))
                    imported += 1
                except Exception as ex:
                    errors.append('Row ' + str(i) + ': ' + str(ex))
        return jsonify({'success': True, 'imported': imported, 'errors': errors})
    except Exception as e:
        return jsonify({'error': str(e)}), 400


if __name__ == '__main__':
    init_db()
    print('=' * 50)
    print('  Sasta Bazar - Skincare E-commerce')
    print('  http://127.0.0.1:8080')
    print('  Admin: http://127.0.0.1:8080/admin')
    print('  Default: admin / admin123')
    print('=' * 50)
    app.run(host='0.0.0.0', port=8080, debug=True, use_reloader=False)
