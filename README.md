# Game Store — Telegram Bot + WebApp

O'yin valyutalari do'koni (PUBG Mobile, Free Fire, CS2, Call of Duty Mobile, FC Mobile, Blood Strike)
va case-opening tizimi. Telegram bot (aiogram 3) + WebApp (Bootstrap 5) + backend (FastAPI).

## Papka tuzilishi

```
game-store-bot/
├── bot/                  # Telegram bot (aiogram)
│   ├── main.py
│   └── config.py
├── backend/              # REST API (FastAPI) — balans, buyurtma, case ochish
│   ├── main.py
│   ├── database.py       # SQLite sxema + boshlang'ich ma'lumotlar (o'yinlar/narxlar)
│   ├── security.py       # Telegram initData ni tekshirish (HMAC)
│   ├── payments.py       # Payme / Uzum Bank stub integratsiyasi
│   └── config.py
├── webapp/               # Frontend (Telegram Mini App)
│   ├── index.html
│   ├── css/style.css
│   └── js/app.js
├── requirements.txt
└── .env.example
```

## 1. O'rnatish

```bash
cd game-store-bot
python -m venv venv
source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

`.env.example` faylini nusxalab `.env` qiling (ham `bot/`, ham `backend/` uchun bitta joyda
saqlashingiz mumkin — `python-dotenv` loyihaning ildiz papkasidagi `.env` faylini ham topadi,
lekin ishonchli bo'lishi uchun uni ikkala papkaga nusxalang yoki `load_dotenv(dotenv_path=...)`
ni moslang):

```bash
cp .env.example bot/.env
cp .env.example backend/.env
```

`BOT_TOKEN` ni [@BotFather](https://t.me/BotFather) dan oling.

## 2. Backendni ishga tushirish

```bash
cd backend
uvicorn main:app --reload --port 8000
```

Birinchi ishga tushganda `game_store.db` (SQLite) avtomatik yaratiladi va
namunaviy o'yinlar/mahsulotlar/case'lar bilan to'ldiriladi (`database.py` ichidagi `seed_if_empty`).

## 3. Webapp'ni hostlash (Telegram faqat HTTPS manzilni qabul qiladi)

Lokal test uchun `ngrok` yoki `cloudflared` orqali tunnel oching:

```bash
cd webapp
python -m http.server 5500
ngrok http 5500        # https://xxxx.ngrok-free.app kabi manzil beradi
```

`webapp/js/app.js` faylida `API_BASE` ni backend manzilingizga o'zgartiring
(ngrok orqali backendni ham ochsangiz, o'sha manzilni yozing).

Productionda webapp'ni oddiy statik hosting (Netlify, Vercel, nginx, GitHub Pages)
orqali joylashtirishingiz mumkin — u faqat HTML/CSS/JS, build kerak emas.

## 4. Botni ishga tushirish

`bot/config.py` dagi `WEBAPP_URL` ni webapp manzilingizga (masalan ngrok yoki
production domeningizga) o'zgartiring, so'ng:

```bash
cd bot
python main.py
```

Botga `/start` yozing — "🎮 Do'konni ochish" tugmasi WebApp'ni ochadi.

## 5. Payme / Uzum Bank integratsiyasi

`backend/payments.py` va `backend/main.py` dagi `/api/topup/callback/payme`
va `/api/topup/callback/uzum` — bu **boshlang'ich skelet**. Haqiqiy ishlashi uchun:

1. **Payme**: https://merchant.paycom.uz da kabinet oching, Kassa yarating,
   `PAYME_MERCHANT_ID` va `PAYME_KEY` ni oling. To'liq protokol (Merchant API,
   JSON-RPC: `CheckPerformTransaction`, `CreateTransaction`, `PerformTransaction`,
   `CancelTransaction`) rasmiy hujjatda: https://developer.help.paycom.uz
2. **Uzum Bank**: https://business.uzumbank.uz orqali onlayn-to'lov xizmatiga ulaning,
   `UZUM_MERCHANT_ID` va `UZUM_SECRET_KEY` ni `.env` ga qo'ying, so'rov/imzo formatini
   ularning hujjatiga moslang (`verify_uzum_signature` shunga tayyorlab qo'yilgan).
3. Ikkala provayder ham **webhook** (callback) yuboradi — shu sabab backend serveringiz
   internetdan ochiq HTTPS manzilda turishi kerak (masalan VPS + nginx + Let's Encrypt).

Callbacklarda imzo/avtorizatsiyani albatta tekshiring (`verify_payme_signature`,
`verify_uzum_signature` — hozircha chaqirilmagan joyларda ham bor, `main.py` ichida
ularni real productionda albatta ishlatib, imzosi noto'g'ri so'rovlarni rad eting).

## 6. Xavfsizlik haqida eslatma

- WebApp'dan kelgan har bir so'rov `X-Init-Data` header orqali Telegram'ning
  `initData` qatorini yuboradi, backend uni `security.py` orqali HMAC bilan tekshiradi.
  Bu — foydalanuvchini soxtalashtirib boshqa birovning balansidan foydalanishni oldini oladi.
- Productionda CORS uchun `.env` dagi `WEBAPP_ORIGIN` ni aniq domeningizga yozing (`*` emas).
- To'lov callbacklarini albatta imzo bilan tekshiring — aks holda balansni
  hech qanday to'lovsiz "to'ldirib" yuborish mumkin bo'lib qoladi.

## 7. Kengaytirish g'oyalari

- Mahsulot yetkazib berish: hozircha `/api/orders` faqat balansdan pul yechadi va
  buyurtma yozadi — haqiqiy UC/Diamond/CP yetkazib berish uchun har bir o'yinning
  o'z top-up API/reseller integratsiyasi kerak bo'ladi (ko'p hollarda bu qo'lda yoki
  yarim-avtomat amalga oshiriladi).
- Admin panel: buyurtmalar/topup'larni ko'rish va tasdiqlash uchun alohida
  `/admin` sahifasi yoki Telegram admin-bot qo'shish mumkin.
