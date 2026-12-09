"""
handlers package
------------------
Expone la función register_all_routers() para registrar, en orden, todos
los routers de la aplicación en el Dispatcher principal.
"""

from aiogram import Dispatcher

from . import start, plans, payments, status, support, admin


def register_all_routers(dp: Dispatcher) -> None:
    # El orden importa: los handlers de pago (pre_checkout / successful_payment)
    # deben estar registrados; aiogram los despacha por tipo de evento, no por
    # orden de prioridad de texto, así que este orden es seguro.
    dp.include_router(start.router)
    dp.include_router(plans.router)
    dp.include_router(payments.router)
    dp.include_router(status.router)
    dp.include_router(support.router)
    dp.include_router(admin.router)
