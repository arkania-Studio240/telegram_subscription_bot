"""
handlers package
------------------
Expone la función register_all_routers() para registrar, en orden, todos
los routers de la aplicación en el Dispatcher principal.
"""

from aiogram import Dispatcher

from . import start, plans, subscribe, review, status, support, admin, family


def register_all_routers(dp: Dispatcher) -> None:
    # El orden importa: review (aprobar/rechazar) debe registrarse antes que
    # nada dependa de estados FSM genéricos, y subscribe debe quedar antes
    # de cualquier handler "catch-all" de mensajes.
    # admin primero: sus comandos deben funcionar aunque el admin esté a medias
    # de un flujo de suscripción (estado FSM 'esperando comprobante').
    dp.include_router(admin.router)
    dp.include_router(family.router)
    dp.include_router(start.router)
    dp.include_router(plans.router)
    dp.include_router(subscribe.router)
    dp.include_router(review.router)
    dp.include_router(status.router)
    dp.include_router(support.router)
