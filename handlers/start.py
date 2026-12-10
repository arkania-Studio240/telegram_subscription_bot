"""
handlers/start.py
-------------------
Comando /start y navegación del menú principal.
"""

from aiogram import Router, F
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import Message, CallbackQuery

from database import db
from keyboards import main_menu_kb
import texts
import app_link

router = Router(name="start")


@router.message(CommandStart(deep_link=True))
async def cmd_start_app(message: Message, command: CommandObject):
    """/start CODIGO desde la app ZaplazTV: vincula el dispositivo con esta cuenta."""
    code = (command.args or "").strip()
    if not app_link.CODE_RX.match(code):
        return await cmd_start(message)
    await db.upsert_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    )
    name = message.from_user.first_name or message.from_user.username or "usuario"
    res = await app_link.link_app(code, message.from_user.id, name)
    if not res.get("ok"):
        text = texts.APP_LINK_EXPIRED if res.get("reason") == "expired" else texts.APP_LINK_ERROR
        return await message.answer(text, parse_mode="Markdown")
    text = texts.APP_LINK_OK_ACTIVE if res.get("active") else texts.APP_LINK_OK_NO_SUB
    await message.answer(text.format(name=name), reply_markup=main_menu_kb(), parse_mode="Markdown")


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
