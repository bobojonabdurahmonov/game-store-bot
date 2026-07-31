import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "Y")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://maimed-sternness-silliness.ngrok-free.dev")  # webapp joylashgan HTTPS manzil
