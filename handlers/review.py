"""
handlers/review.py
---------------------
Revisión administrativa de comprobantes de pago. SOLO un usuario cuyo ID
esté en config.ADMIN_IDS puede aprobar o rechazar un comprobante.

Este archivo contiene el ÚNICO lugar del bot donde una suscripción se
activa a partir de un pago por transferencia: al pulsar "✅ Aprobar",
db.approve_pending_payment() crea el registro definitivo en 'payments' y,
si tiene éxito, se llama a db.create_subscription() para activar el plan.
Si el comprobante ya fue resuelto antes (por otro admin, o dos clics
rápidos del mismo admin), la operación se aborta sin duplicar nada.
"""

from datetime import datetime

from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from config import money, ADMIN_IDS, PLANS
from database import db
from keyboards import admin_review_kb
import texts
import app_link

router = Router(name="review")


def _fmt_date(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M")


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@router.callback_query(F.data.startswith("review:"))
async def cb_review_payment(callback: CallbackQuery, bot: Bot):
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NOT_AUTHORIZED, show_alert=True)
        return

    _, action, pending_id_str = callback.data.split(":")
    pending_id = int(pending_id_str)

    pending = await db.get_pending_payment_by_id(pending_id)
    if not pending:
        await callback.answer("Solicitud no encontrada.", show_alert=True)
        return

    if pending["status"] != "pending":
        # Ya fue aprobado/rechazado antes (por este u otro admin)
        await callback.answer(texts.ADMIN_REVIEW_ALREADY_RESOLVED, show_alert=True)
        return

    plan = PLANS.get(pending["plan"], {"label": pending["plan"]})

    if action == "approve":
        approved = await db.approve_pending_payment(pending_id, callback.from_user.id)
        if not approved:
            await callback.answer(texts.ADMIN_REVIEW_ALREADY_RESOLVED, show_alert=True)
            return

        # Activación automática de la suscripción tras la aprobación manual
        await db.create_subscription(
            user_id=pending["user_id"],
            plan=pending["plan"],
            duration_days=pending["duration_days"],
        )
        sub = await db.get_active_subscription(pending["user_id"])
        await app_link.push_sub(pending["user_id"])   # desbloquea la app al instante

        # Notificar al usuario
        try:
            await bot.send_message(
                pending["user_id"],
                texts.PAYMENT_APPROVED_USER_TEMPLATE.format(
                    plan_label=plan["label"],
                    end_date=_fmt_date(sub["end_date"]),
                    amount=money(pending["amount"]),
                ),
                parse_mode="Markdown",
            )
        except Exception:
            pass

        # Actualizar el mensaje del admin (quitar botones, marcar aprobado)
        suffix = texts.ADMIN_REVIEW_APPROVED_SUFFIX.format(admin_id=callback.from_user.id)
        await _edit_admin_message(callback, suffix)
        await callback.answer("✅ Pago aprobado y suscripción activada.")

    elif action == "reject":
        rejected = await db.reject_pending_payment(pending_id, callback.from_user.id)
        if not rejected:
            await callback.answer(texts.ADMIN_REVIEW_ALREADY_RESOLVED, show_alert=True)
            return

        try:
            await bot.send_message(
                pending["user_id"],
                texts.PAYMENT_REJECTED_USER_TEMPLATE.format(plan_label=plan["label"]),
                parse_mode="Markdown",
            )
        except Exception:
            pass

        suffix = texts.ADMIN_REVIEW_REJECTED_SUFFIX.format(admin_id=callback.from_user.id)
        await _edit_admin_message(callback, suffix)
        await callback.answer("❌ Pago rechazado.")

    else:
        await callback.answer("Acción no reconocida.", show_alert=True)


async def _edit_admin_message(callback: CallbackQuery, suffix: str):
    """
    Quita los botones del mensaje que el admin tocó y añade el resultado
    al final del caption/texto (el mensaje puede ser una foto o un
    documento, por lo que se edita el caption en vez del texto).
    """
    try:
        current_caption = callback.message.caption or callback.message.text or ""
        new_caption = current_caption + suffix
        if callback.message.photo or callback.message.document:
            await callback.message.edit_caption(new_caption, reply_markup=None, parse_mode="Markdown")
        else:
            await callback.message.edit_text(new_caption, reply_markup=None, parse_mode="Markdown")
    except Exception:
        # Si falla la edición (p. ej. mensaje muy viejo), no es crítico.
        pass


@router.message(Command("pendientes", "pending"))
async def cmd_pending(message: Message, bot: Bot):
    """Admin: vuelve a enviar todos los comprobantes pendientes con sus botones."""
    if not _is_admin(message.from_user.id):
        return await message.answer(texts.ADMIN_NOT_AUTHORIZED)
    from handlers.subscribe import send_proof_to_admins
    rows = await db.list_pending_payments()
    if not rows:
        return await message.answer(texts.ADMIN_NO_PENDING)
    await message.answer(f"📥 {len(rows)} comprobante(s) pendiente(s):")
    fails = 0
    for r in rows:
        mention = f"@{r['username']}" if r["username"] else (r["first_name"] or "Usuario")
        ok = await send_proof_to_admins(bot, [message.from_user.id], mention, r["user_id"], r["plan"],
                                        r["duration_days"], r["amount"], r["id"], r["proof_file_id"], r["proof_type"])
        if not ok:
            fails += 1
            await message.answer(
                f"⚠️ No pude mostrar la solicitud {r['id']} (usuario {r['user_id']}). "
                f"Usa los botones de abajo:", reply_markup=admin_review_kb(r["id"]))
    if fails:
        await message.answer("Revisa los logs de Railway para ver el motivo.")
