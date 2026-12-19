"""
handlers/admin.py
--------------------
Panel administrativo protegido por ID de Telegram (ADMIN_IDS en config.py).

Comando /admin y callbacks admin:* solo responden si el user_id del que
escribe está en la lista blanca ADMIN_IDS. Cualquier otro usuario recibe
un mensaje de "no autorizado" y no puede acceder a ninguna estadística.
"""

import re
import time
from datetime import datetime

from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from config import money, ADMIN_IDS, PLANS
from database import db
from keyboards import admin_panel_kb, discount_confirm_kb
import texts
import app_link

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
    family_active = await db.count_family_active()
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
        family_active=family_active,
        total_revenue=money(total_revenue),
        by_plan=by_plan,
        revenue_by_plan=revenue_by_plan,
    )
    await callback.message.edit_text(
        text, reply_markup=admin_panel_kb(), parse_mode="Markdown"
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Descontar tiempo a un usuario:  /descontar <ID|@usuario> <cantidad> <d|m|a>
# ---------------------------------------------------------------------------
MAX_DISCOUNT_DAYS = 3650  # tope de seguridad (10 años)

_UNIT_DAYS = {
    "d": 1, "dia": 1, "dias": 1, "día": 1, "días": 1,
    "m": 30, "mes": 30, "meses": 30,
    "a": 365, "año": 365, "años": 365, "ano": 365, "anos": 365, "y": 365,
}
_UNIT_NAMES = {1: ("día", "días"), 30: ("mes", "meses"), 365: ("año", "años")}


def _fmt_date(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M")


_TOKEN_RX = re.compile(r"([+-]?)\s*(\d+)\s*([a-zA-ZñÑáíÁÍ]+)")


def _parse_amount(parts: list[str]):
    """
    Acepta una o varias cantidades con unidad, con signo opcional:
    ['10', 'd'] / ['10d'] / ['2a', '-31d'] / ['1m', '5d'].
    Los términos se suman (un '-' resta). Devuelve (total_dias, descripcion)
    o None si el formato no es válido o el total no es positivo.
    """
    text = " ".join(parts).strip()
    pos, total, shown = 0, 0, []
    while pos < len(text):
        m = _TOKEN_RX.match(text, pos)
        if not m:
            return None
        sign = -1 if m.group(1) == "-" else 1
        qty, unit = int(m.group(2)), m.group(3).lower()
        if unit not in _UNIT_DAYS:
            return None
        factor = _UNIT_DAYS[unit]
        total += sign * qty * factor
        singular, plural = _UNIT_NAMES[factor]
        shown.append(f"{'-' if sign < 0 else ('+ ' if shown else '')}{qty} {singular if qty == 1 else plural}")
        pos = m.end()
        while pos < len(text) and text[pos] == " ":
            pos += 1
    if not shown or total <= 0:
        return None
    return total, " ".join(shown)


def _who(user) -> str:
    if user["username"]:
        return f"@{user['username']}"
    return user["first_name"] or "Usuario"


@router.callback_query(F.data == "admin:discount")
async def cb_admin_discount_help(callback: CallbackQuery):
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NOT_AUTHORIZED, show_alert=True)
        return
    await callback.message.answer(texts.ADMIN_DISCOUNT_USAGE, parse_mode=None)
    await callback.answer()


@router.message(Command("descontar", "discount"))
async def cmd_discount(message: Message):
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_NOT_AUTHORIZED)
        return

    args = (message.text or "").split()[1:]
    if len(args) < 2:
        await message.answer(texts.ADMIN_DISCOUNT_USAGE, parse_mode=None)
        return
    parsed = _parse_amount(args[1:])
    if not parsed:
        await message.answer(texts.ADMIN_DISCOUNT_USAGE, parse_mode=None)
        return
    days, shown = parsed
    if days > MAX_DISCOUNT_DAYS:
        await message.answer(f"⚠️ El máximo por operación es {MAX_DISCOUNT_DAYS} días.", parse_mode=None)
        return

    user = await db.find_user(args[0])
    if not user:
        await message.answer(texts.ADMIN_DISCOUNT_USER_NOT_FOUND, parse_mode=None)
        return
    sub = await db.get_active_subscription(user["user_id"])
    if not sub:
        await message.answer(texts.ADMIN_DISCOUNT_NO_SUB, parse_mode=None)
        return

    new_end = sub["end_date"] - days * 86400
    text = texts.ADMIN_DISCOUNT_CONFIRM_TEMPLATE.format(
        who=_who(user),
        user_id=user["user_id"],
        plan_label=PLANS.get(sub["plan"], {"label": sub["plan"]})["label"],
        amount=f"{shown} = {days} días",
        old_end=_fmt_date(sub["end_date"]),
        new_end=_fmt_date(new_end),
        warning=texts.ADMIN_DISCOUNT_WARN_EXPIRES if new_end <= time.time() else "",
    )
    await message.answer(text, reply_markup=discount_confirm_kb(user["user_id"], days), parse_mode=None)


@router.callback_query(F.data == "desc:no")
async def cb_discount_cancel(callback: CallbackQuery):
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NOT_AUTHORIZED, show_alert=True)
        return
    await callback.message.edit_text(texts.ADMIN_DISCOUNT_CANCELLED, reply_markup=None, parse_mode=None)
    await callback.answer()


@router.callback_query(F.data.startswith("desc:ok:"))
async def cb_discount_confirm(callback: CallbackQuery, bot: Bot):
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NOT_AUTHORIZED, show_alert=True)
        return

    _, _, uid_str, days_str = callback.data.split(":")
    user_id, days = int(uid_str), int(days_str)
    if not 0 < days <= MAX_DISCOUNT_DAYS:
        await callback.answer("Valor inválido.", show_alert=True)
        return

    result = await db.adjust_subscription_time(user_id, -days * 86400, callback.from_user.id)
    if result is None:
        # Cambió desde que se mostró la confirmación (venció/canceló) o ya se aplicó.
        await callback.message.edit_text(texts.ADMIN_DISCOUNT_NO_SUB, reply_markup=None, parse_mode=None)
        await callback.answer()
        return

    await app_link.push_sub(user_id)  # la app se entera al instante

    user = await db.find_user(str(user_id))
    plan_label = PLANS.get(result["plan"], {"label": result["plan"]})["label"]
    if result["expired"]:
        detail = f"-{days} días. La suscripción quedó vencida."
        notice = texts.USER_DISCOUNT_EXPIRED_TEMPLATE.format(plan_label=plan_label)
    else:
        detail = f"-{days} días. Nuevo vencimiento: {_fmt_date(result['new_end'])}"
        notice = texts.USER_DISCOUNT_NOTICE_TEMPLATE.format(
            plan_label=plan_label, end_date=_fmt_date(result["new_end"])
        )

    try:
        await bot.send_message(user_id, notice, parse_mode="Markdown")
    except Exception:
        pass  # el usuario pudo bloquear el bot

    await callback.message.edit_text(
        texts.ADMIN_DISCOUNT_DONE_TEMPLATE.format(
            who=_who(user) if user else "Usuario", user_id=user_id, detail=detail
        ),
        reply_markup=None,
        parse_mode=None,
    )
    await callback.answer("✅ Descuento aplicado.")
