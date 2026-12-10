"""
handlers/status.py
---------------------
Comando /status, historial de pagos y cancelación de suscripciones.
"""

from datetime import datetime

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from config import money, PLANS
from database import db
from keyboards import back_to_menu_kb, confirm_cancel_kb, main_menu_kb
import texts
import app_link

router = Router(name="status")


def _fmt_date(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M")


async def _render_status(user_id: int) -> str:
    sub = await db.get_active_subscription(user_id)
    if not sub:
        return texts.NO_ACTIVE_SUBSCRIPTION

    plan = PLANS[sub["plan"]]
    days_left = max(0, int((sub["end_date"] - datetime.now().timestamp()) // 86400))
    return texts.STATUS_TEMPLATE.format(
        plan_label=plan["label"],
        status="✅ Activa" if sub["status"] == "active" else sub["status"],
        start_date=_fmt_date(sub["start_date"]),
        end_date=_fmt_date(sub["end_date"]),
        days_left=days_left,
    )


@router.message(Command("status"))
async def cmd_status(message: Message):
    text = await _render_status(message.from_user.id)
    await message.answer(text, reply_markup=back_to_menu_kb(), parse_mode="Markdown")


@router.callback_query(F.data == "menu:status")
async def cb_status(callback: CallbackQuery):
    text = await _render_status(callback.from_user.id)
    await callback.message.edit_text(
        text, reply_markup=back_to_menu_kb(), parse_mode="Markdown"
    )
    await callback.answer()


@router.callback_query(F.data == "menu:history")
async def cb_history(callback: CallbackQuery):
    rows = await db.get_payment_history(callback.from_user.id)
    if not rows:
        text = texts.HISTORY_EMPTY
    else:
        text = texts.HISTORY_HEADER
        for row in rows:
            plan = PLANS.get(row["plan"], {"label": row["plan"]})
            text += texts.HISTORY_ITEM_TEMPLATE.format(
                date=_fmt_date(row["created_at"]),
                plan_label=plan["label"],
                duration=row["duration_days"],
                amount=money(row["amount"]),
            )
    await callback.message.edit_text(
        text, reply_markup=back_to_menu_kb(), parse_mode="Markdown"
    )
    await callback.answer()


@router.callback_query(F.data == "menu:cancel")
async def cb_ask_cancel(callback: CallbackQuery):
    sub = await db.get_active_subscription(callback.from_user.id)
    if not sub:
        await callback.message.edit_text(
            texts.NO_SUBSCRIPTION_TO_CANCEL,
            reply_markup=back_to_menu_kb(),
            parse_mode="Markdown",
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        "⚠️ ¿Seguro que deseas cancelar tu suscripción activa? "
        "Mantendrás el acceso hasta la fecha de vencimiento ya pagada, "
        "pero no se renovará automáticamente.",
        reply_markup=confirm_cancel_kb(),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "cancel:confirm")
async def cb_confirm_cancel(callback: CallbackQuery):
    cancelled = await db.cancel_subscription(callback.from_user.id)
    if cancelled:
        await app_link.push_sub(callback.from_user.id)   # bloquea la app
    text = texts.SUBSCRIPTION_CANCELLED if cancelled else texts.NO_SUBSCRIPTION_TO_CANCEL
    await callback.message.edit_text(
        text, reply_markup=main_menu_kb(), parse_mode="Markdown"
    )
    await callback.answer()
