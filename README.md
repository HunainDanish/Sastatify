# Sasta Bazar — Skincare E-commerce

A customizable skincare webshop with product catalog, cart, checkout, and payment methods.

📖 User Guide — See USER_GUIDE.txt

## Features

- **Storefront**: Homepage, product catalog, categories, search, product detail pages
- **Cart & Checkout**: Add to cart, update quantities, proceed to checkout
- **Payment Methods**: Cash on Delivery (COD) and Stripe card payments (optional)
- **Admin Panel**: Dashboard, products, orders, store settings
- **Customizable**: Store name, tagline, currency, shipping fee, contact info, payment options

## Quick Start

**Option 1 – Double-click** `start.bat` in the `sasta-bazar` folder.

**Option 2 – From terminal:**

```powershell
cd e:\sasta-bazar
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:8080** in your browser.

> **If "can't be reached"**: When Python first runs, Windows Firewall may prompt you to allow access — click **Allow**. Keep the terminal window open while using the site.

- **Store**: http://127.0.0.1:8080  
- **Admin**: http://127.0.0.1:8080/admin (login: `admin` / `admin123`)

## Configuration

### Environment Variables (optional)

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Flask session secret (default: auto-generated) |
| `STRIPE_PUBLIC_KEY` | Stripe publishable key for card payments |
| `STRIPE_SECRET_KEY` | Stripe secret key |
| `STRIPE_WEBHOOK_SECRET` | Stripe webhook signing secret |

### Admin Settings

Go to **Admin → Settings** to customize:

- Store name and tagline  
- Currency symbol (default: Rs.)  
- Support email and phone  
- Shipping fee  
- Tax rate  
- Enable/disable COD and Stripe  

### Stripe Setup

1. Create a [Stripe](https://stripe.com) account  
2. Get your API keys from the Dashboard  
3. Set `STRIPE_PUBLIC_KEY` and `STRIPE_SECRET_KEY` in env or in Admin Settings  
4. Enable Stripe in Admin → Settings  

## Project Structure

```
sasta-bazar/
├── app.py              # Flask app & routes
├── config.py           # Configuration
├── requirements.txt
├── templates/          # HTML templates
├── static/
│   ├── css/style.css
│   └── js/main.js
└── sastabazar.db       # SQLite database (created on first run)
```

## Default Products

The app ships with sample skincare products (serums, cleansers, moisturizers, masks, sunscreen). Edit or add products via the admin API or by extending the admin products UI.

## License

MIT
