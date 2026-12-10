"""
handlers/admin.py
--------------------
Panel administrativo protegido por ID de Telegram (ADMIN_IDS en config.py).

Comando /admin y callbacks admin:* solo responden si el user_id del que
escribe está en la lista blanca ADMIN_IDS. Cualquier otro usuario recibe
un mensaje de "no autorizado" y no puede acceder a ninguna estadística.
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from config import money, ADMIN_IDS, PLANS
from database import db
from keyboards import admin_panel_kb
import texts

router = Router(name="admin")


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_NOT_AUTHORIZED)
        return
    await message.answer(
        texts.ADMIN_PANEL_CAPTION, reply_markup=admin_panel_kb(), parse_mode="Markdown"
    )


@router.callback_query(F.data == "admin:exit")
async def cb_admin_exit(callback: CallbackQuery):
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NOT_AUTHORIZED, show_alert=True)
        return
    await callback.message.delete()
    await callback.answer()


@router.callback_query(F.data == "admin:stats")
async def cb_admin_stats(callback: CallbackQuery):
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NOT_AUTHORIZED, show_alert=True)
        return

    total_users = await db.count_users()
    active_subs = await db.count_active_subscriptions()
    total_payments = await db.count_payments()
    pending_payments = await db.count_pending_payments()
    total_revenue = await db.total_revenue()

    by_plan_rows = await db.count_subscriptions_by_plan()
    if by_plan_rows:
        by_plan = "\n".join(
            f"  • {PLANS.get(r['plan'], {'label': r['plan']})['label']}: {r['c']}"
            for r in by_plan_rows
        )
    else:
        by_plan = "  (sin datos)"

    revenue_rows = await db.revenue_by_plan()
    if revenue_rows:
        revenue_by_plan = "\n".join(
            f"  • {PLANS.get(r['plan'], {'label': r['plan']})['label']}: "
            f"{money(r['total'])} ({r['c']} pagos)"
            for r in revenue_rows
        )
    else:
        revenue_by_plan = "  (sin datos)"

    text = texts.ADMIN_STATS_TEMPLATE.format(
        total_users=total_users,
        active_subs=active_subs,
        total_payments=total_payments,
        pending_payments=pending_payments,
        total_revenue=money(total_revenue),
        by_plan=by_plan,
        revenue_by_plan=revenue_by_plan,
    )
    await callback.message.edit_text(
        text, reply_markup=admin_panel_kb(), parse_mode="Markdown"
    )
    await callback.answer()
