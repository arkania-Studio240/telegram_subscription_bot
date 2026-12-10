"""
handlers/support.py
----------------------
Comando /support.
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from config import APP_API_URL, DOWNLOADER_CODE
from keyboards import back_to_menu_kb, app_download_kb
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


@router.message(Command("app"))
async def cmd_app(message: Message):
    await message.answer(
        texts.APP_DOWNLOAD.format(code=DOWNLOADER_CODE),
        reply_markup=app_download_kb(), parse_mode="Markdown",
    )


@router.callback_query(F.data == "menu:app")
async def cb_app(callback: CallbackQuery):
    await callback.message.edit_text(
        texts.APP_DOWNLOAD.format(code=DOWNLOADER_CODE),
        reply_markup=app_download_kb(), parse_mode="Markdown",
    )
    await callback.answer()


def _legal_url(path: str) -> str:
    """Los documentos viven en el Worker de la app (mismo texto que ve la app)."""
    return APP_API_URL.rstrip("/") + path if APP_API_URL else ""


@router.message(Command("terms"))
async def cmd_terms(message: Message):
    url = _legal_url("/terms")
    await message.answer(
        texts.LEGAL_TERMS.format(url=url) if url else texts.LEGAL_UNAVAILABLE,
        reply_markup=back_to_menu_kb(), parse_mode="Markdown",
    )


@router.message(Command("privacy"))
async def cmd_privacy(message: Message):
    url = _legal_url("/privacy")
    await message.answer(
        texts.LEGAL_PRIVACY.format(url=url) if url else texts.LEGAL_UNAVAILABLE,
        reply_markup=back_to_menu_kb(), parse_mode="Markdown",
    )
