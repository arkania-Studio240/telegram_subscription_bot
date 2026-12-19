"""
scheduler.py
-------------
Tarea en segundo plano (asyncio) que se ejecuta periódicamente mientras
el bot está corriendo. Se encarga de:

1. Avisar a los usuarios cuya suscripción está por vencer
   (EXPIRY_WARNING_DAYS antes del vencimiento), una sola vez por
   suscripción (campo notified_soon).
2. Marcar como 'expired' las suscripciones activas cuya fecha de
   vencimiento ya pasó, y notificar al usuario.

No usa librerías externas de cron: basta con asyncio.sleep dentro de un
bucle infinito, lo cual es compatible con Termux y con cualquier VPS.
"""

import asyncio
import logging
from datetime import datetime

from aiogram import Bot

from config import PLANS, CHECK_INTERVAL_MINUTES, EXPIRY_WARNING_DAYS
from database import db
import texts
import app_link

logger = logging.getLogger(__name__)


def _fmt_date(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M")


def _md_escape(t: str) -> str:
    for ch in "_*`[":
        t = t.replace(ch, "\\" + ch)
    return t


async def _target(user_id: int):
    """(chat_id, prefijo). Las cuentas familiares (id negativo) no tienen Telegram:
    el aviso va al admin que la creó, indicando de quién es."""
    if user_id > 0:
        return user_id, ""
    fam = await db.get_family_account(user_id)
    if not fam:
        return None, ""
    return fam["owner_id"], texts.FAMILY_NOTICE_PREFIX.format(name=_md_escape(fam["name"]))


async def _notify_expiring_soon(bot: Bot):
    now = datetime.now().timestamp()
    threshold = now + EXPIRY_WARNING_DAYS * 86400
    rows = await db.get_subscriptions_expiring_soon(int(threshold))

    for sub in rows:
        plan = PLANS.get(sub["plan"], {"label": sub["plan"]})
        days_left = max(0, int((sub["end_date"] - now) // 86400))
        text = texts.EXPIRY_WARNING_TEMPLATE.format(
            plan_label=plan["label"],
            days_left=days_left,
            end_date=_fmt_date(sub["end_date"]),
        )
        chat, prefix = await _target(sub["user_id"])
        try:
            if chat is not None:
                await bot.send_message(chat, prefix + text, parse_mode="Markdown")
        except Exception as exc:  # El usuario pudo haber bloqueado el bot, etc.
            logger.warning("No se pudo notificar vencimiento próximo a %s: %s", sub["user_id"], exc)
        await db.mark_notified_soon(sub["id"])


async def _expire_overdue_subscriptions(bot: Bot):
    rows = await db.get_expired_active_subscriptions()
    for sub in rows:
        await db.expire_subscription(sub["id"])
        await app_link.push_sub(sub["user_id"])
        plan = PLANS.get(sub["plan"], {"label": sub["plan"]})
        text = texts.EXPIRED_TEMPLATE.format(
            plan_label=plan["label"], end_date=_fmt_date(sub["end_date"])
        )
        chat, prefix = await _target(sub["user_id"])
        try:
            if chat is not None:
                await bot.send_message(chat, prefix + text, parse_mode="Markdown")
        except Exception as exc:
            logger.warning("No se pudo notificar vencimiento a %s: %s", sub["user_id"], exc)


async def run_scheduler(bot: Bot):
    """
    Bucle infinito que corre en segundo plano durante toda la vida del
    proceso del bot (ver main.py: asyncio.create_task(run_scheduler(bot))).
    """
    logger.info("Scheduler de suscripciones iniciado (cada %s minutos).", CHECK_INTERVAL_MINUTES)
    while True:
        try:
            await _notify_expiring_soon(bot)
            await _expire_overdue_subscriptions(bot)
        except Exception:
            logger.exception("Error en el ciclo del scheduler")
        await asyncio.sleep(CHECK_INTERVAL_MINUTES * 60)
