"""
config.py
----------
Configuración central del bot: variables de entorno, planes de suscripción
y parámetros generales. Todos los secretos se cargan desde variables de
entorno (archivo .env) y nunca se escriben directamente en el código.
"""

import os
from dotenv import load_dotenv

# Carga el archivo .env si existe (en producción también puedes exportar
# las variables directamente en el sistema/servidor).
load_dotenv()


def _get_env(name: str, required: bool = True, default=None):
    value = os.getenv(name, default)
    if required and (value is None or value == ""):
        raise RuntimeError(
            f"Falta la variable de entorno obligatoria '{name}'. "
            f"Revisa tu archivo .env (usa .env.example como referencia)."
        )
    return value


# ---------------------------------------------------------------------------
# Credenciales y parámetros básicos
# ---------------------------------------------------------------------------

BOT_TOKEN: str = _get_env("BOT_TOKEN")

# IDs de administradores de Telegram, separados por comas en el .env
# Ejemplo: ADMIN_IDS=123456789,987654321
_admin_ids_raw = _get_env("ADMIN_IDS", required=False, default="")
ADMIN_IDS: set[int] = {
    int(x.strip()) for x in _admin_ids_raw.split(",") if x.strip().isdigit()
}

# Usuario de soporte que se muestra en el comando /support
SUPPORT_USERNAME: str = _get_env("SUPPORT_USERNAME", required=False, default="soporte")

# Ruta del archivo de base de datos SQLite
DB_PATH: str = _get_env("DB_PATH", required=False, default="subscriptions.db")

# Nombre de la tienda / marca que aparece en los textos del bot
BRAND_NAME: str = _get_env("BRAND_NAME", required=False, default="Mi Bot de Suscripciones")

# Conexión con la app ZaplazTV (Worker de Cloudflare). Si se dejan vacíos,
# el bot funciona igual que antes, sin vincular la app.
APP_API_URL: str = _get_env("APP_API_URL", required=False, default="")
APP_API_SECRET: str = _get_env("APP_API_SECRET", required=False, default="")

# Código de Downloader (AFTVnews) para descargar el APK de la app.
DOWNLOADER_CODE: str = _get_env("DOWNLOADER_CODE", required=False, default="3265108")

# Cada cuántos minutos el scheduler revisa vencimientos de suscripciones
CHECK_INTERVAL_MINUTES: int = int(_get_env("CHECK_INTERVAL_MINUTES", required=False, default="60"))

# Con cuántos días de antelación se avisa que la suscripción está por vencer
EXPIRY_WARNING_DAYS: int = int(_get_env("EXPIRY_WARNING_DAYS", required=False, default="3"))

# Cuántos minutos puede permanecer "pendiente de revisión" un comprobante
# antes de poder reenviar uno nuevo (evita que un usuario spamee comprobantes)
PROOF_RESUBMIT_COOLDOWN_MINUTES: int = int(
    _get_env("PROOF_RESUBMIT_COOLDOWN_MINUTES", required=False, default="0")
)

# Símbolo/código de moneda usado para mostrar los precios (no es Telegram Stars)
CURRENCY_LABEL: str = _get_env("CURRENCY_LABEL", required=False, default="ARS")


def money(n) -> str:
    """Formato argentino: 15000 -> "$15.000 ARS"."""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return str(n)
    return f"${n:,}".replace(",", ".") + (f" {CURRENCY_LABEL}" if CURRENCY_LABEL else "")

# Precio promocional del PRIMER MES (duración de 30 días) para usuarios
# que nunca hayan tenido un pago aprobado antes. Aplica sin importar el
# plan elegido (Basic/Premium/VIP). Después de la primera compra, se
# cobra el precio normal de cada plan.
FIRST_MONTH_DISCOUNT_PRICE: int = int(
    _get_env("FIRST_MONTH_DISCOUNT_PRICE", required=False, default="1000")
)

# Texto libre con los datos de pago por transferencia (banco, cuenta,
# titular, Yape/Plin/Nequi/PayPal, etc). Se muestra tal cual al usuario
# cuando elige un plan. Usa "\n" para saltos de línea dentro del .env.
PAYMENT_INSTRUCTIONS: str = _get_env(
    "PAYMENT_INSTRUCTIONS",
    required=False,
    default=(
        "Banco: Mi Banco\n"
        "Titular: Tu Nombre\n"
        "Número de cuenta: 000-000000-000\n"
        "Yape/Plin: 999 999 999"
    ),
).replace("\\n", "\n")


# ---------------------------------------------------------------------------
# Planes y precios (moneda normal, pago por transferencia manual)
# ---------------------------------------------------------------------------
# El pago YA NO se procesa con Telegram Stars: el usuario transfiere el
# monto indicado por fuera del bot (banco, Yape, Plin, PayPal, etc.),
# luego sube el comprobante (foto o PDF) dentro del bot, y un administrador
# aprueba o rechaza manualmente desde Telegram. La suscripción solo se
# activa cuando un admin aprueba el comprobante.
#
# Estructura: PLANS[plan]["durations"][dias] = precio en la moneda definida
# arriba (CURRENCY_LABEL). Puedes modificar estos precios libremente.

PLANS = {
    "basic": {
        "label": "🔹 Basic",
        "description": "Solo TV en vivo. 1 dispositivo.",
        "durations": {
            30: 2000,
            90: 5000,
            365: 18000,
        },
    },
    "premium": {
        "label": "⭐ Premium",
        "description": "TV en vivo + grabar el canal. 2 dispositivos.",
        "durations": {
            30: 3500,
            90: 9000,
            365: 32000,
        },
    },
    "vip": {
        "label": "👑 VIP",
        "description": "TV en vivo + grabar + películas y series + versiones nuevas de la app con aviso. 3 dispositivos.",
        "durations": {
            30: 5000,
            90: 13000,
            365: 45000,
        },
    },
}

# Duraciones válidas (en días) y su etiqueta en español
DURATION_LABELS = {
    30: "30 días (1 mes)",
    90: "90 días (3 meses)",
    365: "365 días (1 año)",
}
