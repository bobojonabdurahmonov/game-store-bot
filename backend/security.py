"""
Telegram WebApp initData ni tekshirish (HMAC-SHA256).
Rasmiy hujjat: https://core.telegram.org/bots/webapps#validating-data-received-via-the-web-app
Bu qadam MAJBURIY, aks holda har kim o'zini boshqa foydalanuvchi
qilib ko'rsatib, uning balansidan foydalanishi mumkin bo'lardi.
"""
import hashlib
import hmac
import json
from urllib.parse import parse_qsl

from config import BOT_TOKEN


def validate_init_data(init_data: str, max_age_seconds: int = 86400):
    """
    init_data - Telegram.WebApp.initData qatori (frontenddan keladi).
    Muvaffaqiyatli bo'lsa foydalanuvchi dict'ini qaytaradi, aks holda None.
    """
    if not init_data:
        return None

    try:
        parsed = dict(parse_qsl(init_data, strict_parsing=True))
    except ValueError:
        return None

    received_hash = parsed.pop("hash", None)
    if not received_hash:
        return None

    data_check_string = "\n".join(
        f"{k}={v}" for k, v in sorted(parsed.items())
    )

    secret_key = hmac.new(
        key=b"WebAppData", msg=BOT_TOKEN.encode(), digestmod=hashlib.sha256
    ).digest()

    calculated_hash = hmac.new(
        key=secret_key, msg=data_check_string.encode(), digestmod=hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        return None

    user_raw = parsed.get("user")
    if not user_raw:
        return None

    user = json.loads(user_raw)
    return user
