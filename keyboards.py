"""
keyboards.py
-------------
Construcción de todos los teclados inline usados por el bot.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CopyTextButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import DOWNLOADER_CODE, money, PLANS, DURATION_LABELS, FIRST_MONTH_DISCOUNT_PRICE
from texts import DURATION_BUTTON_TEMPLATE, DISCOUNT_DURATION_BUTTON_TEMPLATE


def main_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💼 Ver planes", callback_data="menu:plans")
    builder.button(text="📄 Mi estado", callback_data="menu:status")
    builder.button(text="🧾 Historial de pagos", callback_data="menu:history")
    builder.button(text="🛑 Cancelar suscripción", callback_data="menu:cancel")
    builder.button(text="📲 Descargar app", callback_data="menu:app")
    builder.button(text="🆘 Soporte", callback_data="menu:support")
    builder.adjust(1)
    return builder.as_markup()


def plans_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for plan_key, plan in PLANS.items():
        builder.button(text=plan["label"], callback_data=f"plan:{plan_key}")
    builder.button(text="⬅️ Volver al menú", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def durations_kb(plan_key: str, first_time: bool = False) -> InlineKeyboardMarkup:
    """
    first_time=True muestra el precio promocional del primer mes
    (FIRST_MONTH_DISCOUNT_PRICE) en la opción de 30 días, en vez del
    precio normal del plan.
    """
    plan = PLANS[plan_key]
    builder = InlineKeyboardBuilder()
    for days, price in plan["durations"].items():
        label = DURATION_LABELS[days]
        if days == 30 and first_time:
            text = DISCOUNT_DURATION_BUTTON_TEMPLATE.format(
                label=label, price=money(FIRST_MONTH_DISCOUNT_PRICE), original_price=money(price)
            )
        else:
            text = DURATION_BUTTON_TEMPLATE.format(label=label, price=money(price))
        builder.button(text=text, callback_data=f"sub:{plan_key}:{days}")
    builder.button(text="⬅️ Volver a planes", callback_data="menu:plans")
    builder.adjust(1)
    return builder.as_markup()


def back_to_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Volver al menú", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def confirm_cancel_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Sí, cancelar", callback_data="cancel:confirm")
    builder.button(text="❌ No, volver", callback_data="menu:main")
    builder.adjust(2)
    return builder.as_markup()


def admin_panel_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 Estadísticas", callback_data="admin:stats")
    builder.button(text="➖ Descontar tiempo", callback_data="admin:discount")
    builder.button(text="👨‍👩‍👧 Cuentas familiares", callback_data="admin:family")
    builder.button(text="⬅️ Salir", callback_data="admin:exit")
    builder.adjust(1)
    return builder.as_markup()


def discount_confirm_kb(user_id: int, days: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Confirmar", callback_data=f"desc:ok:{user_id}:{days}")
    builder.button(text="❌ Cancelar", callback_data="desc:no")
    builder.adjust(2)
    return builder.as_markup()


def cancel_proof_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Cancelar solicitud", callback_data="proof:cancel")
    builder.adjust(1)
    return builder.as_markup()


def admin_review_kb(pending_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Aprobar", callback_data=f"review:approve:{pending_id}")
    builder.button(text="❌ Rechazar", callback_data=f"review:reject:{pending_id}")
    builder.adjust(2)
    return builder.as_markup()


def pending_options_kb() -> InlineKeyboardMarkup:
    """Opciones cuando el usuario ya tiene un comprobante en revisión."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🔁 Enviar otro comprobante", callback_data="pend:replace")
    builder.button(text="🗑 Cancelar solicitud", callback_data="pend:cancel")
    builder.button(text="⬅️ Volver al menú", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def app_download_kb() -> InlineKeyboardMarkup:
    """Botón que copia el código al portapapeles al tocarlo (sin mensaje extra)."""
    builder = InlineKeyboardBuilder()
    builder.button(
        text=f"📋 Copiar código {DOWNLOADER_CODE}",
        copy_text=CopyTextButton(text=DOWNLOADER_CODE),
    )
    builder.button(text="⬅️ Volver al menú", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def family_delete_kb(user_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🗑 Sí, borrar", callback_data=f"fam:del:{user_id}")
    builder.button(text="❌ Cancelar", callback_data="fam:no")
    builder.adjust(2)
    return builder.as_markup()
