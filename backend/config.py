import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Payme (https://developer.help.paycom.uz/)
PAYME_MERCHANT_ID = os.getenv("PAYME_MERCHANT_ID", "")
PAYME_KEY = os.getenv("PAYME_KEY", "")

# Uzum Bank (https://api.uzumbank.uz/)
UZUM_MERCHANT_ID = os.getenv("UZUM_MERCHANT_ID", "")
UZUM_SECRET_KEY = os.getenv("UZUM_SECRET_KEY", "")

# CORS uchun webapp manzili (masalan https://yourdomain.uz)
WEBAPP_ORIGIN = os.getenv("WEBAPP_ORIGIN", "*")
