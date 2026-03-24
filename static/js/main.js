/* Sasta Bazar - Main JS */
const CART_KEY = 'sasta_bazar_cart';

function getCart() {
    try {
        const raw = localStorage.getItem(CART_KEY);
        return raw ? JSON.parse(raw) : [];
    } catch {
        return [];
    }
}

function saveCart(cart) {
    localStorage.setItem(CART_KEY, JSON.stringify(cart));
    updateCartCount();
}

function addToCart(item) {
    const cart = getCart();
    const idx = cart.findIndex(i => i.id === item.id);
    if (idx >= 0) {
        cart[idx].quantity += item.quantity || 1;
    } else {
        cart.push({
            id: item.id,
            name: item.name,
            price: item.price,
            quantity: item.quantity || 1
        });
    }
    saveCart(cart);
    const count = document.getElementById('cartCount');
    if (count) count.textContent = cart.reduce((s, i) => s + i.quantity, 0);
    return cart;
}

function removeFromCart(productId) {
    let cart = getCart().filter(i => i.id !== productId);
    saveCart(cart);
    return cart;
}

function clearCart() {
    saveCart([]);
}

function updateCartCount() {
    const cart = getCart();
    const total = cart.reduce((s, i) => s + i.quantity, 0);
    const el = document.getElementById('cartCount');
    if (el) el.textContent = total;
}

function escapeHtml(s) {
    const d = document.createElement('div');
    d.textContent = s;
    return d.innerHTML;
}

// Expose for inline scripts
window.getCart = getCart;
window.addToCart = addToCart;
window.removeFromCart = removeFromCart;
window.clearCart = clearCart;
window.escapeHtml = escapeHtml;

// Mobile menu
document.addEventListener('DOMContentLoaded', () => {
    updateCartCount();
    const btn = document.getElementById('mobileMenuBtn');
    const nav = document.querySelector('.main-nav');
    if (btn && nav) {
        btn.onclick = () => nav.classList.toggle('open');
    }
});
