"""
handlers/start.py
-------------------
Comando /start y navegación del menú principal.
"""

from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery

from database import db
from keyboards import main_menu_kb
import texts

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message):
    await db.upsert_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    )
    text = texts.WELCOME.format(name=message.from_user.first_name or "amigo/a")
    await message.answer(text, reply_markup=main_menu_kb(), parse_mode="Markdown")


@router.callback_query(F.data == "menu:main")
async def cb_main_menu(callback: CallbackQuery):
    await callback.message.edit_text(
        texts.MAIN_MENU_CAPTION,
        reply_markup=main_menu_kb(),
        parse_mode="Markdown",
    )
    await callback.answer()
