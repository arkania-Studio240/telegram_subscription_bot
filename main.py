"""
main.py
--------
Punto de entrada de la aplicación. Inicializa la base de datos, el bot,
el dispatcher con todos los routers, y lanza el scheduler de vencimientos
en segundo plano junto con el polling de Telegram.

Ejecución:
    python main.py
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, ADMIN_IDS
from database import db
from handlers import register_all_routers
from scheduler import run_scheduler
import app_link


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def main():
    # 1. Inicializar base de datos (crea tablas si no existen)
    await db.init()
    logger.info("Base de datos inicializada.")
    await app_link.sync_all()   # envía las suscripciones activas a la app ZaplazTV

    # 2. Crear bot y dispatcher
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN),
    )
    # MemoryStorage mantiene el estado (FSM) del flujo de "esperando
    # comprobante" mientras el proceso del bot está corriendo. Si necesitas
    # que el estado sobreviva a un reinicio del proceso, puedes cambiar a
    # un storage persistente (p. ej. RedisStorage), pero no es necesario
    # para el funcionamiento normal del bot.
    dp = Dispatcher(storage=MemoryStorage())

    # 3. Registrar todos los handlers
    register_all_routers(dp)

    # 4. Lanzar el scheduler de vencimientos en segundo plano
    scheduler_task = asyncio.create_task(run_scheduler(bot))

    # 5. Eliminar cualquier webhook previo (necesario si se alternó con polling)
    await bot.delete_webhook(drop_pending_updates=True)

    # Aviso a los admins: confirma que ADMIN_IDS está bien configurado
    logger.info("Admins configurados: %s", ADMIN_IDS or "NINGUNO (revisa ADMIN_IDS)")
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, "✅ Bot en línea. Eres administrador: aquí te llegarán los comprobantes.\nUsa /pendientes para ver los que estén esperando.", parse_mode=None)
        except Exception as exc:
            logger.warning("No se pudo avisar al admin %s (¿envió /start al bot?): %s", admin_id, exc)

    logger.info("Bot iniciado. Esperando actualizaciones (polling)...")
    try:
        await dp.start_polling(bot)
    finally:
        scheduler_task.cancel()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot detenido manualmente.")
