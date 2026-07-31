"""
Game Store bot (aiogram 3.x)
Ishga tushirish: python main.py
"""
import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, WEBAPP_URL

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


def webapp_inline_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎮 Do'konni ochish", web_app=WebAppInfo(url=WEBAPP_URL))]
        ]
    )


def webapp_reply_kb() -> ReplyKeyboardMarkup:
    """Pastki reply-klaviaturada doim ko'rinib turadigan tugma."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🛍 Do'kon", web_app=WebAppInfo(url=WEBAPP_URL))]],
        resize_keyboard=True,
    )


@dp.message(CommandStart())
async def cmd_start(message: Message):
    text = (
        f"Salom, <b>{message.from_user.full_name}</b>! 👋\n\n"
        "Bu yerda siz sevimli o'yinlaringiz uchun valyuta sotib olishingiz "
        "va cooldan qiziqarli case'larni ochishingiz mumkin:\n\n"
        "🔫 PUBG Mobile — UC\n"
        "🔥 Free Fire — Diamond\n"
        "🎯 CS2 — Skinlar\n"
        "🪖 Call of Duty Mobile — CP\n"
        "⚽ FC Mobile — Coins\n"
        "💀 Blood Strike — Gold\n\n"
        "Boshlash uchun quyidagi tugmani bosing 👇"
    )
    await message.answer(text, reply_markup=webapp_inline_kb())
    await message.answer("Yoki pastdagi doimiy tugmadan foydalaning:", reply_markup=webapp_reply_kb())


@dp.message(Command("shop"))
async def cmd_shop(message: Message):
    await message.answer("Do'konni ochish uchun bosing 👇", reply_markup=webapp_inline_kb())


@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "ℹ️ Buyruqlar:\n"
        "/start — botni ishga tushirish va do'konni ochish\n"
        "/shop — do'kon webapp'ini ochish\n"
        "/help — yordam"
    )


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
