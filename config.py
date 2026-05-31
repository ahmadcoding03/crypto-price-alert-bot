import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

FREE_TIER_LIMIT = 3
CHECK_INTERVAL_SECONDS = 60
DB_PATH = "alerts.db"

STRIPE_PROVIDER_TOKEN = os.getenv("STRIPE_PROVIDER_TOKEN", "")

SUBSCRIPTION_PLANS = {
    "basic": {
        "title": "Basic Plan",
        "description": "Unlimited price alerts for 30 days",
        "price": 500,
        "label": "Basic - $5/mo",
    },
    "pro": {
        "title": "Pro Plan",
        "description": "Unlimited alerts + portfolio tracking for 30 days",
        "price": 1500,
        "label": "Pro - $15/mo",
    },
}
