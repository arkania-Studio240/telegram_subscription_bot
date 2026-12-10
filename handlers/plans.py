"""
handlers/plans.py
-------------------
Comando /plans y navegación por planes/duraciones.
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from config import money, PLANS, FIRST_MONTH_DISCOUNT_PRICE
from database import db
from keyboards import plans_kb, durations_kb
import texts

router = Router(name="plans")


@router.message(Command("plans"))
async def cmd_plans(message: Message):
    await message.answer(
        texts.PLANS_CAPTION, reply_markup=plans_kb(), parse_mode="Markdown"
    )


@router.callback_query(F.data == "menu:plans")
async def cb_show_plans(callback: CallbackQuery):
    await callback.message.edit_text(
        texts.PLANS_CAPTION, reply_markup=plans_kb(), parse_mode="Markdown"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("plan:"))
async def cb_plan_detail(callback: CallbackQuery):
    plan_key = callback.data.split(":")[1]
    plan = PLANS.get(plan_key)
    if not plan:
        await callback.answer("Plan no encontrado.", show_alert=True)
        return

    first_time = await db.is_first_time_buyer(callback.from_user.id)

    text = texts.PLAN_DETAIL_TEMPLATE.format(
        label=plan["label"], description=plan["description"]
    )
    if first_time:
        text += texts.PLAN_DETAIL_FIRST_TIME_NOTE.format(
            discount_price=money(FIRST_MONTH_DISCOUNT_PRICE)
        )

    await callback.message.edit_text(
        text,
        reply_markup=durations_kb(plan_key, first_time=first_time),
        parse_mode="Markdown",
    )
    await callback.answer()
