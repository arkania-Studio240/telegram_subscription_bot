"""
handlers/subscribe.py
-----------------------
Flujo de suscripción con pago por TRANSFERENCIA MANUAL (ya no Telegram
Stars). El usuario:

1. Elige plan y duración (callback "sub:plan:dias").
2. El bot le muestra el monto a pagar y los datos de transferencia
   (config.PAYMENT_INSTRUCTIONS), y entra en el estado
   SubscribeStates.waiting_proof esperando que envíe una foto o un
   documento (PDF/imagen) como comprobante.
3. Al recibir el comprobante, se guarda en la tabla 'pending_payments'
   (estado 'pending') y se reenvía a TODOS los administradores
   (config.ADMIN_IDS) con botones "Aprobar" / "Rechazar".
4. La activación de la suscripción NUNCA ocurre automáticamente en este
   archivo: solo sucede cuando un administrador aprueba el comprobante
   (ver handlers/review.py). No se simula ni se asume ningún pago.

Protección contra solicitudes duplicadas: mientras el usuario tenga un
comprobante en estado 'pending', no puede enviar uno nuevo (debe esperar
la resolución del admin o cancelar la solicitud actual).
"""

import logging

from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from config import (
    money,
    PLANS,
    DURATION_LABELS,
    ADMIN_IDS,
    PAYMENT_INSTRUCTIONS,
    FIRST_MONTH_DISCOUNT_PRICE,
)
from database import db
from keyboards import plans_kb, cancel_proof_kb, admin_review_kb, back_to_menu_kb, pending_options_kb
from handlers.states import SubscribeStates
import texts

router = Router(name="subscribe")
logger = logging.getLogger(__name__)


@router.message(Command("subscribe"))
async def cmd_subscribe(message: Message):
    """/subscribe muestra los planes para iniciar el proceso de suscripción."""
    await message.answer(
        texts.PLANS_CAPTION, reply_markup=plans_kb(), parse_mode="Markdown"
    )


@router.callback_query(F.data.startswith("sub:"))
async def cb_request_payment(callback: CallbackQuery, state: FSMContext):
    """El usuario eligió plan + duración: se muestran instrucciones de pago."""
    _, plan_key, days_str = callback.data.split(":")
    days = int(days_str)

    plan = PLANS.get(plan_key)
    if not plan or days not in plan["durations"]:
        await callback.answer("Opción no válida.", show_alert=True)
        return

    # Protección anti-duplicados: no permitir una segunda solicitud mientras
    # haya una pendiente de revisión.
    existing = await db.get_pending_request(callback.from_user.id)
    if existing:
        await callback.answer()
        await callback.message.edit_text(
            texts.PROOF_ALREADY_PENDING,
            reply_markup=pending_options_kb(),
            parse_mode="Markdown",
        )
        return

    amount = plan["durations"][days]

    # Descuento de bienvenida: 30 días al precio promocional, solo si el
    # usuario nunca tuvo un pago aprobado antes. Se recalcula aquí (no solo
    # en el teclado) para que el monto cobrado sea siempre el correcto,
    # incluso si el usuario tardó en enviar el comprobante.
    if days == 30:
        first_time = await db.is_first_time_buyer(callback.from_user.id)
        if first_time:
            amount = FIRST_MONTH_DISCOUNT_PRICE

    duration_label = DURATION_LABELS[days]

    await state.set_state(SubscribeStates.waiting_proof)
    await state.update_data(plan=plan_key, days=days, amount=amount)

    text = texts.PAYMENT_REQUEST_TEMPLATE.format(
        plan_label=plan["label"],
        duration_label=duration_label,
        amount=money(amount),
        payment_instructions=PAYMENT_INSTRUCTIONS,
    )

    await callback.message.edit_text(
        text, reply_markup=cancel_proof_kb(), parse_mode="Markdown"
    )
    await callback.answer()


@router.callback_query(F.data == "proof:cancel", SubscribeStates.waiting_proof)
async def cb_cancel_proof(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        texts.PROOF_CANCELLED, reply_markup=back_to_menu_kb(), parse_mode="Markdown"
    )
    await callback.answer()


@router.message(SubscribeStates.waiting_proof, F.photo | F.document)
async def msg_receive_proof(message: Message, state: FSMContext, bot: Bot):
    """Recibe la foto/documento del comprobante y lo envía a revisión."""
    data = await state.get_data()
    plan_key = data.get("plan")
    days = data.get("days")
    amount = data.get("amount")

    plan = PLANS.get(plan_key)
    if not plan or days not in plan.get("durations", {}):
        # El estado quedó corrupto o desincronizado: reinicia el flujo.
        await state.clear()
        await message.answer(
            "Ocurrió un problema con tu solicitud. Por favor usa /plans para "
            "intentarlo de nuevo.",
            reply_markup=back_to_menu_kb(),
        )
        return

    # Si ya había uno pendiente, el nuevo lo reemplaza (el anterior queda
    # retirado y sus botones de Aprobar dejan de funcionar).
    await db.withdraw_pending(message.from_user.id)

    if message.photo:
        proof_file_id = message.photo[-1].file_id
        proof_type = "photo"
    else:
        proof_file_id = message.document.file_id
        proof_type = "document"

    pending_id = await db.create_pending_payment(
        user_id=message.from_user.id,
        plan=plan_key,
        duration_days=days,
        amount=amount,
        proof_file_id=proof_file_id,
        proof_type=proof_type,
    )

    await state.clear()

    duration_label = DURATION_LABELS[days]

    # Confirmación al usuario
    await message.answer(
        texts.PROOF_RECEIVED_USER.format(
            plan_label=plan["label"], duration_label=duration_label
        ),
        reply_markup=back_to_menu_kb(),
        parse_mode="Markdown",
    )

    # Reenvío a todos los administradores configurados
    user = message.from_user
    user_mention = f"@{user.username}" if user.username else (user.first_name or "Usuario")
    sent = await send_proof_to_admins(bot, ADMIN_IDS, user_mention, user.id, plan_key, days, amount,
                                      pending_id, proof_file_id, proof_type)
    if sent == 0:
        logger.error("El comprobante %s no llegó a ningún admin. ADMIN_IDS=%s", pending_id, ADMIN_IDS)


async def send_proof_to_admins(bot: Bot, admin_ids, user_mention: str, user_id: int, plan_key: str,
                               days: int, amount, pending_id: int, proof_file_id: str, proof_type: str) -> int:
    """Envía el comprobante con botones Aprobar/Rechazar. Devuelve a cuántos admins llegó."""
    plan = PLANS.get(plan_key, {"label": plan_key})
    caption = texts.PROOF_RECEIVED_ADMIN_TEMPLATE.format(
        user_mention=user_mention,
        user_id=user_id,
        plan_label=plan["label"],
        duration_label=DURATION_LABELS.get(days, f"{days} días"),
        amount=money(amount),
        pending_id=pending_id,
    )
    sent = 0
    for admin_id in admin_ids:
        send = bot.send_photo if proof_type == "photo" else bot.send_document
        try:
            await send(admin_id, proof_file_id, caption=caption,
                       reply_markup=admin_review_kb(pending_id), parse_mode="Markdown")
            sent += 1
        except Exception as exc:
            # Un nombre con "_" o "*" rompe el Markdown: se reintenta como texto plano.
            logger.warning("Comprobante %s a admin %s falló con Markdown: %s", pending_id, admin_id, exc)
            try:
                await send(admin_id, proof_file_id, caption=caption.replace("*", "").replace("`", ""),
                           reply_markup=admin_review_kb(pending_id), parse_mode=None)
                sent += 1
            except Exception as exc2:
                logger.error("No se pudo enviar el comprobante %s al admin %s: %s", pending_id, admin_id, exc2)
    return sent


@router.callback_query(F.data == "pend:cancel")
async def cb_pending_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    row = await db.withdraw_pending(callback.from_user.id)
    await callback.message.edit_text(
        texts.PROOF_WITHDRAWN if row else texts.NO_PENDING_PROOF,
        reply_markup=back_to_menu_kb(), parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "pend:replace")
async def cb_pending_replace(callback: CallbackQuery, state: FSMContext):
    row = await db.withdraw_pending(callback.from_user.id)
    if not row:
        await callback.message.edit_text(texts.NO_PENDING_PROOF, reply_markup=back_to_menu_kb())
        return await callback.answer()
    # Conserva el mismo plan, duración y monto de la solicitud anterior
    await state.set_state(SubscribeStates.waiting_proof)
    await state.update_data(plan=row["plan"], days=row["duration_days"], amount=row["amount"])
    plan = PLANS.get(row["plan"], {"label": row["plan"]})
    await callback.message.edit_text(
        texts.PROOF_REPLACE_PROMPT.format(
            plan_label=plan["label"],
            duration_label=DURATION_LABELS.get(row["duration_days"], f'{row["duration_days"]} días')),
        reply_markup=cancel_proof_kb(), parse_mode="Markdown",
    )
    await callback.answer()


@router.message(SubscribeStates.waiting_proof)
async def msg_invalid_proof(message: Message):
    """Cualquier otro tipo de mensaje mientras se espera el comprobante."""
    await message.answer(texts.PROOF_INVALID_CONTENT, parse_mode="Markdown")
