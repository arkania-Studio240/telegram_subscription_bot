"""
handlers/support.py
----------------------
Comando /support.
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from keyboards import back_to_menu_kb
import texts

router = Router(name="support")


@router.message(Command("support"))
async def cmd_support(message: Message):
    await message.answer(
        texts.SUPPORT_TEMPLATE, reply_markup=back_to_menu_kb(), parse_mode="Markdown"
    )


@router.callback_query(F.data == "menu:support")
async def cb_support(callback: CallbackQuery):
    await callback.message.edit_text(
        texts.SUPPORT_TEMPLATE, reply_markup=back_to_menu_kb(), parse_mode="Markdown"
    )
    await callback.answer()
