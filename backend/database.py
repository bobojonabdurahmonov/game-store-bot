"""
SQLite ustida ishlaydigan oddiy ma'lumotlar bazasi qatlami.
Bot va backend bitta fayl (game_store.db) ni ishlatadi.
"""
import sqlite3
import os
import json
import time

DB_PATH = os.path.join(os.path.dirname(__file__), "game_store.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    tg_id INTEGER PRIMARY KEY,
    username TEXT,
    first_name TEXT,
    balance INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    currency_name TEXT NOT NULL,
    icon TEXT NOT NULL,
    color TEXT NOT NULL,
    banner TEXT
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL REFERENCES games(id),
    title TEXT NOT NULL,
    amount INTEGER NOT NULL,
    price INTEGER NOT NULL,
    bonus_label TEXT
);

CREATE TABLE IF NOT EXISTS cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL REFERENCES games(id),
    name TEXT NOT NULL,
    price INTEGER NOT NULL,
    image TEXT
);

CREATE TABLE IF NOT EXISTS case_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL REFERENCES cases(id),
    name TEXT NOT NULL,
    rarity TEXT NOT NULL,
    chance REAL NOT NULL,
    value INTEGER NOT NULL,
    image TEXT
);

CREATE TABLE IF NOT EXISTS topups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER NOT NULL REFERENCES users(tg_id),
    amount INTEGER NOT NULL,
    method TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    provider_trans_id TEXT,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER NOT NULL REFERENCES users(tg_id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    price INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'completed',
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER NOT NULL REFERENCES users(tg_id),
    case_item_id INTEGER NOT NULL REFERENCES case_items(id),
    obtained_at INTEGER NOT NULL
);
"""


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    seed_if_empty(conn)
    conn.close()


def seed_if_empty(conn):
    cur = conn.execute("SELECT COUNT(*) c FROM games")
    if cur.fetchone()["c"] > 0:
        return

    games = [
        # code, name, currency_name, icon(emoji/svg-key), color, banner
        ("pubg", "PUBG Mobile", "UC", "coin", "#F4B740", None),
        ("freefire", "Free Fire", "Diamond", "gem", "#33D6A6", None),
        ("cs2", "CS2", "Skin", "crate", "#FF8A3D", None),
        ("codm", "Call of Duty Mobile", "CP", "chip", "#5B8CFF", None),
        ("fc", "FC Mobile", "FC Coins", "ball", "#4CD964", None),
        ("bloodstrike", "Blood Strike", "Gold", "skull", "#FF5D73", None),
    ]
    conn.executemany(
        "INSERT INTO games (code,name,currency_name,icon,color,banner) VALUES (?,?,?,?,?,?)",
        games,
    )
    conn.commit()

    game_ids = {r["code"]: r["id"] for r in conn.execute("SELECT id,code FROM games")}

    products = [
        # pubg UC
        (game_ids["pubg"], "60 UC", 60, 12000, None),
        (game_ids["pubg"], "325 UC", 325, 58000, "+25 bonus"),
        (game_ids["pubg"], "660 UC", 660, 112000, "+60 bonus"),
        (game_ids["pubg"], "1800 UC", 1800, 285000, "+200 bonus"),
        (game_ids["pubg"], "3850 UC", 3850, 580000, "+400 bonus"),
        # free fire diamond
        (game_ids["freefire"], "115 Diamond", 115, 14000, None),
        (game_ids["freefire"], "240 Diamond", 240, 28000, "+10 bonus"),
        (game_ids["freefire"], "610 Diamond", 610, 68000, "+30 bonus"),
        (game_ids["freefire"], "1240 Diamond", 1240, 135000, "+70 bonus"),
        # cs2 skin uchun donat (deposit game currency emas, wallet)
        (game_ids["cs2"], "50 000 so'mlik hamyon", 50000, 50000, None),
        (game_ids["cs2"], "100 000 so'mlik hamyon", 100000, 100000, "+5% bonus"),
        (game_ids["cs2"], "250 000 so'mlik hamyon", 250000, 250000, "+8% bonus"),
        # codm CP
        (game_ids["codm"], "80 CP", 80, 13000, None),
        (game_ids["codm"], "400 CP", 400, 62000, "+40 bonus"),
        (game_ids["codm"], "800 CP", 800, 118000, "+80 bonus"),
        # fc coins
        (game_ids["fc"], "1000 FC Coins", 1000, 20000, None),
        (game_ids["fc"], "5000 FC Coins", 5000, 95000, "+300 bonus"),
        # bloodstrike gold
        (game_ids["bloodstrike"], "500 Gold", 500, 15000, None),
        (game_ids["bloodstrike"], "1500 Gold", 1500, 42000, "+100 bonus"),
    ]
    conn.executemany(
        "INSERT INTO products (game_id,title,amount,price,bonus_label) VALUES (?,?,?,?,?)",
        products,
    )

    cases = [
        (game_ids["cs2"], "Chimera Case", 25000, None),
        (game_ids["cs2"], "Dragon Lore Case", 60000, None),
        (game_ids["pubg"], "Classic Crate", 15000, None),
        (game_ids["pubg"], "Premium Crate", 35000, None),
        (game_ids["freefire"], "Incubator - Faded Wheel", 12000, None),
        (game_ids["bloodstrike"], "Neon Vault", 18000, None),
    ]
    conn.executemany(
        "INSERT INTO cases (game_id,name,price,image) VALUES (?,?,?,?)", cases
    )
    conn.commit()

    case_ids = {r["name"]: r["id"] for r in conn.execute("SELECT id,name FROM cases")}

    def items_for(case_name, items):
        cid = case_ids[case_name]
        return [(cid, n, r, c, v, None) for (n, r, c, v) in items]

    case_items = []
    case_items += items_for("Chimera Case", [
        ("AK-47 | Redline (FT)", "Restricted", 35.0, 45000),
        ("M4A4 | Desert-Strike (MW)", "Mil-Spec", 40.0, 20000),
        ("USP-S | Cortex (FT)", "Classified", 15.0, 120000),
        ("AWP | Chromatic Aberration (FT)", "Covert", 8.0, 350000),
        ("★ Karambit | Doppler (FN)", "Extraordinary", 2.0, 2500000),
    ])
    case_items += items_for("Dragon Lore Case", [
        ("Glock-18 | Water Elemental (MW)", "Restricted", 40.0, 60000),
        ("M4A1-S | Golden Coil (MW)", "Classified", 30.0, 180000),
        ("AK-47 | Vulcan (FT)", "Covert", 20.0, 650000),
        ("AWP | Dragon Lore (FT)", "Extraordinary", 10.0, 4200000),
    ])
    case_items += items_for("Classic Crate", [
        ("School Uniform", "Common", 45.0, 8000),
        ("Desert Digital Set", "Uncommon", 30.0, 18000),
        ("Glacier Set", "Rare", 18.0, 45000),
        ("Joker Set (Level 3 Helmet)", "Mythic", 7.0, 150000),
    ])
    case_items += items_for("Premium Crate", [
        ("Camo Parachute", "Common", 40.0, 12000),
        ("Pharaoh X-Suit", "Rare", 35.0, 60000),
        ("Glowing Mane Set", "Mythic", 20.0, 180000),
        ("Golden Custom AKM Skin", "Legendary", 5.0, 550000),
    ])
    case_items += items_for("Incubator - Faded Wheel", [
        ("Weapon Loot Crate", "Common", 50.0, 6000),
        ("Ghost Rider Bundle", "Rare", 30.0, 35000),
        ("Faded Wheel Skyler Bundle", "Legendary", 20.0, 120000),
    ])
    case_items += items_for("Neon Vault", [
        ("Neon Dragon Blade", "Rare", 40.0, 25000),
        ("Cyber Punk Set", "Epic", 35.0, 70000),
        ("Blood Strike Golden AWM", "Legendary", 25.0, 260000),
    ])

    conn.executemany(
        "INSERT INTO case_items (case_id,name,rarity,chance,value,image) VALUES (?,?,?,?,?,?)",
        case_items,
    )
    conn.commit()


def now_ts():
    return int(time.time())
