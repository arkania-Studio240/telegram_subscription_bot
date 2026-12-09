"""
handlers/payments.py
----------------------
Núcleo de pagos con Telegram Stars (XTR).

Flujo:
1. El usuario elige plan + duración -> cb_create_invoice envía una factura
   (bot.send_invoice) con currency="XTR" y provider_token="" (requisito de
   Telegram para bienes/servicios digitales pagados con Stars).
2. Telegram envía un PreCheckoutQuery -> lo respondemos con
   answer_pre_checkout_query(ok=True) tras validar que el plan existe.
3. Si el usuario completa el pago, Telegram entrega un mensaje con
   message.successful_payment, que es la ÚNICA fuente de verdad de que el
   pago fue realmente verificado por Telegram. No se simula ningún pago:
   solo procesamos suscripciones a partir de este evento real.
4. Protección anti-duplicados: cada successful_payment trae un
   telegram_payment_charge_id único. Antes de activar la suscripción,
   comprobamos que ese ID no se haya procesado antes.
"""

import time
from datetime import datetime

from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    PreCheckoutQuery,
    LabeledPrice,
)

from config import PLANS, DURATION_LABELS
from database import db
from keyboards import back_to_menu_kb, plans_kb
import texts

router = Router(name="payments")


def _fmt_date(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M")


@router.message(Command("subscribe"))
async def cmd_subscribe(message: Message):
    """/subscribe muestra los planes para iniciar el proceso de suscripción."""
    await message.answer(
        texts.PLANS_CAPTION, reply_markup=plans_kb(), parse_mode="Markdown"
    )


@router.callback_query(F.data.startswith("sub:"))
async def cb_create_invoice(callback: CallbackQuery, bot: Bot):
    """Genera y envía la factura de pago con Telegram Stars."""
    _, plan_key, days_str = callback.data.split(":")
    days = int(days_str)

    plan = PLANS.get(plan_key)
    if not plan or days not in plan["durations"]:
        await callback.answer("Opción no válida.", show_alert=True)
        return

    price_stars = plan["durations"][days]
    duration_label = DURATION_LABELS[days]

    title = texts.INVOICE_TITLE_TEMPLATE.format(
        plan_label=plan["label"], duration_label=duration_label
    )
    description = texts.INVOICE_DESCRIPTION_TEMPLATE.format(
        plan_label=plan["label"], duration_label=duration_label
    )

    # El payload codifica la info necesaria para procesar el pago luego.
    # user_id y timestamp lo hacen único por intento de compra.
    payload = f"{plan_key}:{days}:{callback.from_user.id}:{int(time.time())}"

    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title=title,
        description=description,
        payload=payload,
        provider_token="",  # Obligatorio vacío para pagos con Telegram Stars
        currency="XTR",
        prices=[LabeledPrice(label=title, amount=price_stars)],
    )
    await callback.answer()


@router.pre_checkout_query()
async def process_pre_checkout(pre_checkout_q: PreCheckoutQuery, bot: Bot):
    """
    Telegram requiere responder en menos de 10 segundos. Aquí validamos
    que el payload corresponda a un plan/duración existentes antes de
    aprobar el cobro.
    """
    try:
        plan_key, days_str, user_id_str, _ts = pre_checkout_q.invoice_payload.split(":")
        days = int(days_str)
        plan = PLANS.get(plan_key)
        if not plan or days not in plan["durations"]:
            await bot.answer_pre_checkout_query(
                pre_checkout_q.id,
                ok=False,
                error_message="El plan seleccionado ya no está disponible. Intenta de nuevo con /plans.",
            )
            return
        await bot.answer_pre_checkout_query(pre_checkout_q.id, ok=True)
    except Exception:
        await bot.answer_pre_checkout_query(
            pre_checkout_q.id,
            ok=False,
            error_message="No se pudo validar el pago. Intenta nuevamente.",
        )


@router.message(F.successful_payment)
async def process_successful_payment(message: Message):
    """
    Único punto donde se activan suscripciones. Se dispara exclusivamente
    cuando Telegram confirma un pago real y verificado (evento
    successful_payment). No existe ninguna otra vía para activar un plan.
    """
    sp = message.successful_payment
    plan_key, days_str, _user_id_str, _ts = sp.invoice_payload.split(":")
    days = int(days_str)
    plan = PLANS[plan_key]
    user_id = message.from_user.id

    # --- Protección contra pagos duplicados ---
    already_processed = await db.payment_exists(sp.telegram_payment_charge_id)
    if already_processed:
        await message.answer(texts.PAYMENT_DUPLICATE, parse_mode="Markdown")
        return

    inserted = await db.record_payment(
        user_id=user_id,
        plan=plan_key,
        duration_days=days,
        amount_stars=sp.total_amount,
        telegram_charge_id=sp.telegram_payment_charge_id,
        provider_charge_id=sp.provider_payment_charge_id,
        invoice_payload=sp.invoice_payload,
    )

    if not inserted:
        # Carrera entre dos eventos simultáneos con el mismo charge_id
        await message.answer(texts.PAYMENT_DUPLICATE, parse_mode="Markdown")
        return

    # Activación automática de la suscripción
    await db.create_subscription(user_id=user_id, plan=plan_key, duration_days=days)
    sub = await db.get_active_subscription(user_id)

    text = texts.PAYMENT_SUCCESS_TEMPLATE.format(
        plan_label=plan["label"],
        end_date=_fmt_date(sub["end_date"]),
        amount=sp.total_amount,
        charge_id=sp.telegram_payment_charge_id,
    )
    await message.answer(text, reply_markup=back_to_menu_kb(), parse_mode="Markdown")
