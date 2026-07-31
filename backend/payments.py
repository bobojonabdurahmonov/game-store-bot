"""
Payme va Uzum Bank bilan integratsiya uchun joy (stub).

Haqiqiy ishga tushirish uchun sizga har ikkala provayderdan
merchant kabinet ochib, MERCHANT_ID va maxfiy kalitlarni olishingiz kerak:
  - Payme: https://merchant.paycom.uz  (Cards -> Kassa -> Sozlamalar)
  - Uzum Bank: https://business.uzumbank.uz (Onlayn to'lovlar bo'limi)

Quyidagi funksiyalar hozircha "mock" (soxta) tarzda ishlaydi:
create_* funksiyalari to'lov havolasi/invoice yaratadi,
webhook handlerlar (main.py da) esa provayderdan kelgan
"to'lov muvaffaqiyatli" xabarini balans qo'shishga ishlatadi.

Har bir provayder o'z protokoliga ega (Payme - JSON-RPC merchant API,
Uzum - REST + HMAC imzo), shu sababli ular alohida modulga ajratildi.
"""
from config import PAYME_MERCHANT_ID, UZUM_MERCHANT_ID


def create_payme_invoice(topup_id: int, amount_som: int) -> str:
    """
    Payme checkout havolasini quradi.
    Amount PAYME uchun tiyin (som*100) da yuboriladi.
    """
    amount_tiyin = amount_som * 100
    # Payme checkout URL formati: https://checkout.paycom.uz/{base64(params)}
    import base64

    params = f"m={PAYME_MERCHANT_ID};ac.order_id={topup_id};a={amount_tiyin}"
    encoded = base64.b64encode(params.encode()).decode()
    return f"https://checkout.paycom.uz/{encoded}"


def create_uzum_invoice(topup_id: int, amount_som: int) -> str:
    """
    Uzum Bank uchun to'lov invoysi (real integratsiyada bu yerda
    ularning REST API'siga so'rov yuborilib, invoice_id qaytariladi).
    Hozircha demo/sandbox havola qaytaramiz.
    """
    return f"https://web.uzumbank.uz/checkout?merchant={UZUM_MERCHANT_ID}&order_id={topup_id}&amount={amount_som}"


def verify_payme_signature(request_headers: dict) -> bool:
    """Payme so'rovlari Basic Auth (Paycom:KEY) orqali keladi."""
    from config import PAYME_KEY
    import base64

    auth = request_headers.get("Authorization", "")
    if not auth.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(auth.split(" ", 1)[1]).decode()
        login, key = decoded.split(":", 1)
    except Exception:
        return False
    return login == "Paycom" and key == PAYME_KEY


def verify_uzum_signature(payload: dict, signature: str) -> bool:
    """Uzum HMAC-SHA256 imzosini tekshirish (o'z hujjatlariga qarab moslang)."""
    import hmac
    import hashlib
    import json
    from config import UZUM_SECRET_KEY

    body = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    expected = hmac.new(
        UZUM_SECRET_KEY.encode(), body.encode(), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
