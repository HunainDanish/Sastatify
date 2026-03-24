"""Sasta Bazar - Skincare E-commerce Configuration"""
import os

SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
STRIPE_PUBLIC_KEY = os.environ.get('STRIPE_PUBLIC_KEY', 'pk_test_placeholder')
STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY', 'sk_test_placeholder')
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET', '')

# Store customization (can be changed via admin)
DEFAULT_STORE_NAME = 'Sasta Bazar'
DEFAULT_TAGLINE = 'Affordable Skincare for Everyone'
DEFAULT_CURRENCY = 'PKR'  # Pakistani Rupee - common for "Sasta"
SUPPORT_EMAIL = 'support@sastabazar.com'
SUPPORT_PHONE = '+92 300 1234567'
