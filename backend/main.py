"""
Game Store — backend API (FastAPI)
Ishga tushirish:  uvicorn main:app --reload --port 8000
"""
import random
from typing import Optional

from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from database import init_db, get_conn, now_ts
from security import validate_init_data
from config import WEBAPP_ORIGIN
import payments

app = FastAPI(title="Game Store API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[WEBAPP_ORIGIN] if WEBAPP_ORIGIN != "*" else ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


# ---------- yordamchi ----------

def get_user_from_init_data(x_init_data: Optional[str]):
    """
    Har bir himoyalangan so'rov Telegram.WebApp.initData ni
    X-Init-Data header orqali yuboradi. Shu yerda tekshiriladi.
    """
    user = validate_init_data(x_init_data or "")
    if not user:
        raise HTTPException(status_code=401, detail="init_data noto'g'ri yoki eskirgan")
    return user


def ensure_user(conn, tg_user: dict):
    row = conn.execute(
        "SELECT * FROM users WHERE tg_id=?", (tg_user["id"],)
    ).fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO users (tg_id, username, first_name, balance, created_at) VALUES (?,?,?,0,?)",
            (tg_user["id"], tg_user.get("username"), tg_user.get("first_name"), now_ts()),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE tg_id=?", (tg_user["id"],)).fetchone()
    else:
        # username o'zgargan bo'lishi mumkin, yangilab qo'yamiz
        conn.execute(
            "UPDATE users SET username=?, first_name=? WHERE tg_id=?",
            (tg_user.get("username"), tg_user.get("first_name"), tg_user["id"]),
        )
        conn.commit()
    return row


# ---------- profil ----------

@app.get("/api/me")
def me(x_init_data: Optional[str] = Header(None)):
    tg_user = get_user_from_init_data(x_init_data)
    conn = get_conn()
    row = ensure_user(conn, tg_user)
    conn.close()
    return {
        "tg_id": row["tg_id"],
        "username": row["username"],
        "first_name": row["first_name"],
        "balance": row["balance"],
    }


# ---------- o'yinlar / menyu ----------

@app.get("/api/games")
def list_games():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM games").fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/api/games/{code}/products")
def game_products(code: str):
    conn = get_conn()
    game = conn.execute("SELECT * FROM games WHERE code=?", (code,)).fetchone()
    if not game:
        conn.close()
        raise HTTPException(404, "O'yin topilmadi")
    products = conn.execute(
        "SELECT * FROM products WHERE game_id=? ORDER BY price", (game["id"],)
    ).fetchall()
    conn.close()
    return {"game": dict(game), "products": [dict(p) for p in products]}


class OrderRequest(BaseModel):
    product_id: int
    player_id: Optional[str] = None  # o'yindagi ID (UID) - yetkazib berish uchun


@app.post("/api/orders")
def create_order(payload: OrderRequest, x_init_data: Optional[str] = Header(None)):
    tg_user = get_user_from_init_data(x_init_data)
    conn = get_conn()
    user = ensure_user(conn, tg_user)

    product = conn.execute(
        "SELECT * FROM products WHERE id=?", (payload.product_id,)
    ).fetchone()
    if not product:
        conn.close()
        raise HTTPException(404, "Mahsulot topilmadi")

    if user["balance"] < product["price"]:
        conn.close()
        raise HTTPException(400, "Balansda mablag' yetarli emas")

    conn.execute("UPDATE users SET balance = balance - ? WHERE tg_id=?", (product["price"], user["tg_id"]))
    conn.execute(
        "INSERT INTO orders (tg_id, product_id, price, status, created_at) VALUES (?,?,?,?,?)",
        (user["tg_id"], product["id"], product["price"], "completed", now_ts()),
    )
    conn.commit()
    new_balance = conn.execute("SELECT balance FROM users WHERE tg_id=?", (user["tg_id"],)).fetchone()["balance"]
    conn.close()
    return {"status": "ok", "new_balance": new_balance, "product": dict(product)}


# ---------- caselar ----------

@app.get("/api/cases")
def list_cases(game: Optional[str] = None):
    conn = get_conn()
    if game:
        rows = conn.execute(
            """SELECT c.*, g.code as game_code, g.name as game_name, g.color as game_color
               FROM cases c JOIN games g ON g.id=c.game_id WHERE g.code=?""",
            (game,),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT c.*, g.code as game_code, g.name as game_name, g.color as game_color
               FROM cases c JOIN games g ON g.id=c.game_id"""
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/api/cases/{case_id}")
def case_detail(case_id: int):
    conn = get_conn()
    case = conn.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
    if not case:
        conn.close()
        raise HTTPException(404, "Case topilmadi")
    items = conn.execute("SELECT * FROM case_items WHERE case_id=?", (case_id,)).fetchall()
    conn.close()
    return {"case": dict(case), "items": [dict(i) for i in items]}


@app.post("/api/cases/{case_id}/open")
def open_case(case_id: int, x_init_data: Optional[str] = Header(None)):
    tg_user = get_user_from_init_data(x_init_data)
    conn = get_conn()
    user = ensure_user(conn, tg_user)

    case = conn.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
    if not case:
        conn.close()
        raise HTTPException(404, "Case topilmadi")

    if user["balance"] < case["price"]:
        conn.close()
        raise HTTPException(400, "Balansda mablag' yetarli emas")

    items = conn.execute("SELECT * FROM case_items WHERE case_id=?", (case_id,)).fetchall()
    weights = [i["chance"] for i in items]
    won = random.choices(items, weights=weights, k=1)[0]

    conn.execute("UPDATE users SET balance = balance - ? WHERE tg_id=?", (case["price"], user["tg_id"]))
    conn.execute(
        "INSERT INTO inventory (tg_id, case_item_id, obtained_at) VALUES (?,?,?)",
        (user["tg_id"], won["id"], now_ts()),
    )
    conn.commit()
    new_balance = conn.execute("SELECT balance FROM users WHERE tg_id=?", (user["tg_id"],)).fetchone()["balance"]
    conn.close()

    return {"status": "ok", "won_item": dict(won), "new_balance": new_balance}


@app.get("/api/inventory")
def inventory(x_init_data: Optional[str] = Header(None)):
    tg_user = get_user_from_init_data(x_init_data)
    conn = get_conn()
    user = ensure_user(conn, tg_user)
    rows = conn.execute(
        """SELECT inv.id, inv.obtained_at, ci.name, ci.rarity, ci.value, ci.image
           FROM inventory inv JOIN case_items ci ON ci.id = inv.case_item_id
           WHERE inv.tg_id=? ORDER BY inv.obtained_at DESC""",
        (user["tg_id"],),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------- balans to'ldirish (Payme / Uzum) ----------

class TopupRequest(BaseModel):
    amount: int
    method: str  # "payme" | "uzum"


@app.post("/api/topup")
def create_topup(payload: TopupRequest, x_init_data: Optional[str] = Header(None)):
    tg_user = get_user_from_init_data(x_init_data)
    if payload.method not in ("payme", "uzum"):
        raise HTTPException(400, "Noto'g'ri to'lov usuli")
    if payload.amount < 1000:
        raise HTTPException(400, "Minimal summa 1000 so'm")

    conn = get_conn()
    user = ensure_user(conn, tg_user)
    cur = conn.execute(
        "INSERT INTO topups (tg_id, amount, method, status, created_at) VALUES (?,?,?,?,?)",
        (user["tg_id"], payload.amount, payload.method, "pending", now_ts()),
    )
    conn.commit()
    topup_id = cur.lastrowid
    conn.close()

    if payload.method == "payme":
        pay_url = payments.create_payme_invoice(topup_id, payload.amount)
    else:
        pay_url = payments.create_uzum_invoice(topup_id, payload.amount)

    return {"topup_id": topup_id, "pay_url": pay_url}


@app.post("/api/topup/callback/payme")
async def payme_callback(payload: dict):
    """
    Payme Merchant API (JSON-RPC) webhookining soddalashtirilgan ko'rinishi.
    Productionda to'liq metodlar kerak: CheckPerformTransaction,
    CreateTransaction, PerformTransaction, CancelTransaction va h.k.
    Bu yerda faqat "to'lov muvaffaqiyatli tugadi" holatini balans qo'shishga bog'laymiz.
    """
    order_id = payload.get("params", {}).get("account", {}).get("order_id")
    if not order_id:
        raise HTTPException(400, "order_id topilmadi")
    _mark_topup_paid(int(order_id), "payme")
    return {"result": {"success": True}}


@app.post("/api/topup/callback/uzum")
async def uzum_callback(payload: dict):
    order_id = payload.get("order_id")
    if not order_id:
        raise HTTPException(400, "order_id topilmadi")
    _mark_topup_paid(int(order_id), "uzum")
    return {"success": True}


def _mark_topup_paid(topup_id: int, method: str):
    conn = get_conn()
    topup = conn.execute("SELECT * FROM topups WHERE id=? AND method=?", (topup_id, method)).fetchone()
    if not topup or topup["status"] == "paid":
        conn.close()
        return
    conn.execute("UPDATE topups SET status='paid' WHERE id=?", (topup_id,))
    conn.execute("UPDATE users SET balance = balance + ? WHERE tg_id=?", (topup["amount"], topup["tg_id"]))
    conn.commit()
    conn.close()
