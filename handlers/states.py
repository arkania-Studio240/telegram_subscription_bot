"""
handlers/states.py
---------------------
Estados finitos (FSM) usados durante el flujo de suscripción por
transferencia manual.
"""

from aiogram.fsm.state import State, StatesGroup


class SubscribeStates(StatesGroup):
    waiting_proof = State()
