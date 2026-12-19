"""
texts.py
---------
Textos centralizados en español para mantener la interfaz del bot
consistente y fácil de traducir/editar en un solo lugar.
"""

from config import (
    BRAND_NAME,
    SUPPORT_USERNAME,
    DURATION_LABELS,
    EXPIRY_WARNING_DAYS,
    CURRENCY_LABEL,
)

WELCOME = (
    f"👋 ¡Hola, {{name}}!\n\n"
    f"Bienvenido a *{BRAND_NAME}*.\n\n"
    "Aquí puedes gestionar tu suscripción, ver los planes disponibles "
    "y activar tu plan mediante transferencia: eliges un plan, realizas "
    "el pago por tu medio preferido y subes el comprobante para su "
    "aprobación.\n\n"
    "Usa el menú de abajo para comenzar 👇\n\n"
    "Al usar el bot y la app aceptas los /terms y la /privacy."
)

LEGAL_TERMS = "📄 *Términos de uso*\n\n{url}"
LEGAL_PRIVACY = "🔒 *Política de privacidad*\n\n{url}"
LEGAL_UNAVAILABLE = "Los documentos legales no están disponibles por ahora. Contacta a /support."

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

DURATION_BUTTON_TEMPLATE = f"{{label}} — {{price}}"
DISCOUNT_DURATION_BUTTON_TEMPLATE = (
    f"{{label}} — 🎉 {{price}} (antes {{original_price}})"
)

PLAN_DETAIL_FIRST_TIME_NOTE = (
    "\n\n🎉 *¡Oferta de bienvenida!* Tu primer mes (30 días) tiene un "
    f"precio especial de *{{discount_price}}*, sin importar "
    "el plan que elijas."
)

# --- Flujo de pago por transferencia manual ---

PAYMENT_REQUEST_TEMPLATE = (
    "💳 *Pago del plan {plan_label} — {duration_label}*\n\n"
    f"Monto a transferir: *{{amount}}*\n\n"
    "📌 *Datos para la transferencia:*\n"
    "{payment_instructions}\n\n"
    "Una vez realizado el pago, *envía aquí mismo una foto o PDF* del "
    "comprobante de transferencia. Lo revisaremos y activaremos tu "
    "suscripción en cuanto se confirme.\n\n"
    "Puedes cancelar esta solicitud con el botón de abajo."
)

PROOF_CANCELLED = "❌ Solicitud de pago cancelada."

PROOF_INVALID_CONTENT = (
    "⚠️ Por favor envía el comprobante como *foto* o *documento PDF/imagen*. "
    "Cualquier otro tipo de mensaje no será aceptado como comprobante."
)

PROOF_ALREADY_PENDING = (
    "⏳ Ya tienes un comprobante *pendiente de revisión*.\n\n"
    "Si te equivocaste de foto o de plan, puedes enviar otro comprobante "
    "(reemplaza al anterior) o cancelar la solicitud."
)

PROOF_REPLACE_PROMPT = (
    "🔁 Solicitud anterior retirada.\n\n"
    "Envía ahora la nueva *foto* o *PDF* del comprobante para el plan "
    "*{plan_label}* ({duration_label})."
)

PROOF_WITHDRAWN = "🗑 Tu solicitud fue cancelada. Puedes elegir un plan de nuevo cuando quieras."

NO_PENDING_PROOF = "No tienes ningún comprobante pendiente."

ADMIN_NO_PENDING = "✅ No hay comprobantes pendientes de revisión."

PROOF_RECEIVED_USER = (
    "📤 *Comprobante recibido*\n\n"
    "Tu comprobante para el plan *{plan_label}* ({duration_label}) fue "
    "enviado a revisión. Te avisaremos en cuanto sea aprobado y tu "
    "suscripción se active automáticamente."
)

PROOF_RECEIVED_ADMIN_TEMPLATE = (
    "🧾 *Nuevo comprobante de pago*\n\n"
    "👤 Usuario: {user_mention} (ID: `{user_id}`)\n"
    "📦 Plan: {plan_label}\n"
    "🗓 Duración: {duration_label}\n"
    f"💰 Monto: {{amount}}\n"
    "🔖 Solicitud ID: `{pending_id}`"
)

PAYMENT_APPROVED_USER_TEMPLATE = (
    "✅ *¡Pago aprobado!*\n\n"
    "Tu suscripción *{plan_label}* ha sido activada correctamente.\n\n"
    "🗓 Vence el: {end_date}\n"
    f"💰 Monto confirmado: {{amount}}\n\n"
    "¡Gracias por tu confianza!"
)

PAYMENT_REJECTED_USER_TEMPLATE = (
    "❌ *Pago no confirmado*\n\n"
    "Tu comprobante para el plan *{plan_label}* no pudo ser validado.\n\n"
    "Si crees que es un error, contacta a /support, o vuelve a intentarlo "
    "con /plans."
)

ADMIN_REVIEW_APPROVED_SUFFIX = "\n\n✅ *Aprobado por admin {admin_id}*"
ADMIN_REVIEW_REJECTED_SUFFIX = "\n\n❌ *Rechazado por admin {admin_id}*"
ADMIN_REVIEW_ALREADY_RESOLVED = "⚠️ Esta solicitud ya fue procesada antes."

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
    "👨‍👩‍👧 Cuentas familiares activas: {family_active}\n"
    "💳 Pagos aprobados: {total_payments}\n"
    "⏳ Comprobantes pendientes de revisión: {pending_payments}\n"
    f"💰 Ingresos totales: " "{total_revenue}\n\n"
    "*Suscripciones activas por plan:*\n{by_plan}\n\n"
    "*Ingresos por plan:*\n{revenue_by_plan}"
)

ADMIN_DISCOUNT_USAGE = (
    "➖ Descontar tiempo a un usuario\n\n"
    "Uso:\n"
    "/descontar <ID o @usuario> <cantidad> <unidad>\n\n"
    "Unidades: d = días, m = meses (30 días), a = años (365 días)\n\n"
    "Ejemplos:\n"
    "/descontar 123456789 10 d\n"
    "/descontar @juan 1 m\n"
    "/descontar 123456789 2a\n"
    "/descontar 123456789 2a -31d   (se pueden combinar; el - resta)"
)
ADMIN_DISCOUNT_USER_NOT_FOUND = "⚠️ No encontré ese usuario. Tiene que haber escrito al bot al menos una vez."
ADMIN_DISCOUNT_NO_SUB = "⚠️ Ese usuario no tiene una suscripción activa."
ADMIN_DISCOUNT_CONFIRM_TEMPLATE = (
    "➖ Confirmar descuento\n\n"
    "Usuario: {who} ({user_id})\n"
    "Plan: {plan_label}\n"
    "Descuento: {amount}\n"
    "Vence ahora: {old_end}\n"
    "Quedaría en: {new_end}{warning}"
)
ADMIN_DISCOUNT_WARN_EXPIRES = "\n\n⚠️ Con este descuento la suscripción quedaría VENCIDA y el usuario perdería el acceso a la app."
ADMIN_DISCOUNT_DONE_TEMPLATE = "✅ Listo. {who} ({user_id}): {detail}"
ADMIN_DISCOUNT_CANCELLED = "❌ Descuento cancelado."
USER_DISCOUNT_NOTICE_TEMPLATE = (
    "ℹ️ Un administrador ajustó tu suscripción *{plan_label}*.\n"
    "Nuevo vencimiento: *{end_date}*\n\n"
    "Si crees que es un error, escribe a soporte."
)
USER_DISCOUNT_EXPIRED_TEMPLATE = (
    "ℹ️ Un administrador ajustó tu suscripción *{plan_label}* y quedó *vencida*.\n\n"
    "Puedes renovarla desde el menú. Si crees que es un error, escribe a soporte."
)

HISTORY_EMPTY = "No tienes pagos aprobados todavía."
HISTORY_HEADER = "🧾 *Historial de pagos*\n\n"
HISTORY_ITEM_TEMPLATE = (
    f"• {{date}} — {{plan_label}} ({{duration}} días) — {{amount}}\n"
)


# ---------------------------------------------------------------------------
# App ZaplazTV
# ---------------------------------------------------------------------------
APP_LINK_OK_ACTIVE = "✅ *{name}*, tu cuenta quedó vinculada.\nYa puedes entrar en *ZaplazTV* 📺"
APP_LINK_OK_NO_SUB = (
    "🔗 *{name}*, tu cuenta quedó vinculada, pero no tienes una suscripción activa.\n"
    "Elige un plan aquí abajo y, cuando se apruebe tu pago, la app se desbloqueará sola."
)
APP_LINK_EXPIRED = "❌ Ese código no es válido o ya caducó. Genera uno nuevo en la app."
APP_LINK_ERROR = "⚠️ No se pudo conectar con la app ahora mismo. Inténtalo de nuevo en un momento."


APP_DOWNLOAD = (
    "📲 *Descargar ZaplazTV*\n\n"
    "1️⃣ Instala la app *Downloader* en tu TV/Fire Stick/Android.\n"
    "2️⃣ Toca el botón de abajo para *copiar el código*.\n"
    "3️⃣ Abre Downloader, pega el código en la barra y pulsa *Ir*.\n\n"
    "Código: `{code}`"
)


# ---------------------------------------------------------------------------
# Cuentas familiares (solo admins)
# ---------------------------------------------------------------------------
FAMILY_USAGE = (
    "👨‍👩‍👧 Cuentas familiares\n\n"
    "Cada familiar tiene SU PROPIA cuenta en la app: su plan, sus dispositivos y su vencimiento, "
    "separados de los tuyos. No necesitan Telegram.\n\n"
    "Crear:\n"
    "/familiar <plan> <duración> <nombre>\n"
    "  Planes: basic, premium, vip · Unidades: d días, m meses, a años\n"
    "  Ej: /familiar vip 1a Mamá\n"
    "  Ej: /familiar premium 3 m Hermano Juan\n\n"
    "Vincular su dispositivo (el familiar abre la app y te dice el código de 6 caracteres):\n"
    "/vincular <ID> <CÓDIGO>\n\n"
    "Ver todas: /familia\n"
    "Renovar: /renovar_familiar <ID> <cantidad> <unidad>\n"
    "Borrar: /borrar_familiar <ID>"
)
FAMILY_BAD_PLAN = "⚠️ Plan inválido. Usa: {plans}."
FAMILY_BAD_DURATION = "⚠️ Duración inválida. Ejemplos: 30d, 1m, 1a, 2 m."
FAMILY_BAD_NAME = "⚠️ Falta el nombre del familiar (máx. 30 caracteres)."
FAMILY_NOT_FOUND = "⚠️ No encontré esa cuenta familiar. Mira los ID con /familia."
FAMILY_CREATED = (
    "✅ Cuenta familiar creada\n\n"
    "Nombre: {name}\n"
    "ID: {uid}\n"
    "Plan: {plan_label}\n"
    "Vence: {end}\n\n"
    "Siguiente paso: que abra la app en su dispositivo y te pase el código de 6 caracteres de la pantalla de inicio. "
    "Luego envíame:\n/vincular {uid} CÓDIGO"
)
FAMILY_LIST_EMPTY = "Todavía no creaste cuentas familiares. Mira /admin → Familia."
FAMILY_LIST_HEADER = "👨‍👩‍👧 Cuentas familiares\n\n"
FAMILY_LIST_ITEM = "• {name} (ID {uid}) — {plan_label} — {estado}\n"
FAMILY_LINK_USAGE = "Uso: /vincular <ID> <CÓDIGO>\nEl código son 6 letras/números y aparece en la app del familiar."
FAMILY_LINK_NO_SUB = "⚠️ Esa cuenta no tiene suscripción activa. Renuévala con /renovar_familiar."
FAMILY_LINK_OK = "✅ Listo: el dispositivo quedó vinculado a la cuenta de {name}. La app entra sola en unos segundos."
FAMILY_LINK_EXPIRED = "⌛ Ese código caducó (duran 10 minutos). Que lo genere de nuevo en la app y envíalo otra vez."
FAMILY_LINK_ERROR = "⚠️ No pude vincularlo. Revisa el código, o que APP_API_URL/APP_API_SECRET estén bien configurados."
FAMILY_RENEW_USAGE = "Uso: /renovar_familiar <ID> <cantidad> <unidad>\nEj: /renovar_familiar -3 1 m"
FAMILY_RENEWED = "✅ {name} (ID {uid}): {plan_label} renovado {shown}. Nuevo vencimiento: {end}"
FAMILY_DELETE_CONFIRM = "🗑 ¿Borrar la cuenta de {name} (ID {uid})?\nPerderá el acceso a la app de inmediato."
FAMILY_DELETED = "🗑 Cuenta de {name} borrada. La app ya no la deja entrar."
FAMILY_DELETE_CANCELLED = "❌ No se borró nada."
FAMILY_NOTICE_PREFIX = "👨‍👩‍👧 Cuenta familiar *{name}*\n\n"
