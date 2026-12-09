"""
texts.py
---------
Textos centralizados en español para mantener la interfaz del bot
consistente y fácil de traducir/editar en un solo lugar.
"""

from config import BRAND_NAME, SUPPORT_USERNAME, DURATION_LABELS, EXPIRY_WARNING_DAYS

WELCOME = (
    f"👋 ¡Hola, {{name}}!\n\n"
    f"Bienvenido a *{BRAND_NAME}*.\n\n"
    "Aquí puedes gestionar tu suscripción, ver los planes disponibles "
    "y realizar pagos de forma segura con *Telegram Stars* ⭐.\n\n"
    "Usa el menú de abajo para comenzar 👇"
)

MAIN_MENU_CAPTION = "📋 *Menú principal*\n\nSelecciona una opción:"

PLANS_CAPTION = (
    "💼 *Planes disponibles*\n\n"
    "Elige el plan que mejor se adapte a ti. Luego podrás elegir la "
    "duración de la suscripción.\n"
)

PLAN_DETAIL_TEMPLATE = (
    "{label}\n"
    "_{description}_\n\n"
    "Selecciona la duración de tu suscripción:"
)

DURATION_BUTTON_TEMPLATE = "{label} — ⭐ {price} Stars"

INVOICE_TITLE_TEMPLATE = "Suscripción {plan_label} — {duration_label}"
INVOICE_DESCRIPTION_TEMPLATE = (
    "Activación de la suscripción {plan_label} por {duration_label}. "
    "Pago procesado de forma segura mediante Telegram Stars."
)

PAYMENT_SUCCESS_TEMPLATE = (
    "✅ *¡Pago confirmado!*\n\n"
    "Tu suscripción *{plan_label}* ha sido activada correctamente.\n\n"
    "🗓 Vence el: {end_date}\n"
    "⭐ Monto pagado: {amount} Stars\n"
    "🔖 ID de transacción: `{charge_id}`\n\n"
    "¡Gracias por tu confianza!"
)

PAYMENT_DUPLICATE = (
    "⚠️ Este pago ya fue registrado anteriormente. No se realizó ningún "
    "cargo adicional ni se duplicó tu suscripción."
)

NO_ACTIVE_SUBSCRIPTION = (
    "ℹ️ No tienes ninguna suscripción activa en este momento.\n\n"
    "Usa /plans para ver los planes disponibles."
)

STATUS_TEMPLATE = (
    "📄 *Estado de tu suscripción*\n\n"
    "Plan: {plan_label}\n"
    "Estado: {status}\n"
    "Inicio: {start_date}\n"
    "Vence: {end_date}\n"
    "Días restantes: {days_left}\n"
)

SUBSCRIPTION_CANCELLED = (
    "🛑 Tu suscripción ha sido *cancelada*.\n\n"
    "Seguirás teniendo acceso hasta la fecha de vencimiento ya pagada, "
    "pero no se generarán renovaciones automáticas."
)

NO_SUBSCRIPTION_TO_CANCEL = (
    "No encontramos ninguna suscripción activa para cancelar."
)

EXPIRY_WARNING_TEMPLATE = (
    "⏰ *Tu suscripción está por vencer*\n\n"
    "Tu plan *{plan_label}* vence en {days_left} día(s), el {end_date}.\n\n"
    "Usa /plans para renovar y no perder el acceso."
)

EXPIRED_TEMPLATE = (
    "❌ *Tu suscripción ha vencido*\n\n"
    "Tu plan *{plan_label}* venció el {end_date}.\n\n"
    "Usa /plans cuando quieras renovar tu acceso."
)

SUPPORT_TEMPLATE = (
    "🆘 *Soporte*\n\n"
    f"Si tienes dudas, problemas con un pago o necesitas ayuda, "
    f"contáctanos: @{SUPPORT_USERNAME}\n\n"
    "Por favor incluye tu ID de usuario de Telegram y una breve "
    "descripción del problema."
)

ADMIN_NOT_AUTHORIZED = "🚫 No tienes permisos para acceder a este panel."

ADMIN_PANEL_CAPTION = "🛠 *Panel administrativo*\n\nSelecciona una opción:"

ADMIN_STATS_TEMPLATE = (
    "📊 *Estadísticas generales*\n\n"
    "👥 Usuarios registrados: {total_users}\n"
    "✅ Suscripciones activas: {active_subs}\n"
    "💳 Pagos procesados: {total_payments}\n"
    "⭐ Ingresos totales: {total_revenue} Stars\n\n"
    "*Suscripciones activas por plan:*\n{by_plan}\n\n"
    "*Ingresos por plan:*\n{revenue_by_plan}"
)

HISTORY_EMPTY = "No tienes pagos registrados todavía."
HISTORY_HEADER = "🧾 *Historial de pagos*\n\n"
HISTORY_ITEM_TEMPLATE = (
    "• {date} — {plan_label} ({duration} días) — ⭐ {amount} Stars\n"
    "  ID: `{charge_id}`\n"
)
