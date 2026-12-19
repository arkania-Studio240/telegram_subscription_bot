"""
handlers/family.py
--------------------
Cuentas familiares: el admin (creador) crea cuentas para su gente. Cada una es
una cuenta DISTINTA en la app (su propio plan, dispositivos y vencimiento) y
no necesita Telegram.

Comandos (solo ADMIN_IDS):
    /familiar <plan> <duración> <nombre>   crea la cuenta + suscripción
    /vincular <ID> <CÓDIGO>                vincula el dispositivo del familiar
    /familia                               lista las cuentas
    /renovar_familiar <ID> <cant> <unidad> suma tiempo
    /borrar_familiar <ID>                  la elimina (con confirmación)
"""

import re
import time
from datetime import datetime

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from config import ADMIN_IDS, PLANS
from database import db
from keyboards import family_delete_kb
from handlers.admin import _parse_amount, MAX_DISCOUNT_DAYS
import texts
import app_link

router = Router(name="family")

_CTRL_RX = re.compile(r"[\x00-\x1f\x7f]")
_AMOUNT_RX = re.compile(r"^\d+[a-zA-ZñÑáíÁÍ]+$")


def _is_admin(uid: int) -> bool:
    return uid in ADMIN_IDS


def _fmt(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M")


def _plan_label(plan: str) -> str:
    return PLANS.get(plan, {"label": plan})["label"]


async def _deny(message: Message) -> bool:
    if _is_admin(message.from_user.id):
        return False
    await message.answer(texts.ADMIN_NOT_AUTHORIZED)
    return True


@router.callback_query(F.data == "admin:family")
async def cb_family_help(callback: CallbackQuery):
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NOT_AUTHORIZED, show_alert=True)
        return
    await callback.message.answer(texts.FAMILY_USAGE, parse_mode=None)
    await callback.answer()


@router.message(Command("familiar"))
async def cmd_familiar(message: Message):
    if await _deny(message):
        return
    args = (message.text or "").split()[1:]
    if len(args) < 3:
        return await message.answer(texts.FAMILY_USAGE, parse_mode=None)

    plan = args[0].lower()
    if plan not in PLANS:
        return await message.answer(texts.FAMILY_BAD_PLAN.format(plans=", ".join(PLANS)), parse_mode=None)

    # Duración: "1m" (un token) o "1 m" (dos tokens). El resto es el nombre.
    if _AMOUNT_RX.match(args[1]):
        amount_tokens, rest = [args[1]], args[2:]
    elif args[1].isdigit() and len(args) >= 4:
        amount_tokens, rest = args[1:3], args[3:]
    else:
        return await message.answer(texts.FAMILY_BAD_DURATION, parse_mode=None)
    parsed = _parse_amount(amount_tokens)
    if not parsed or parsed[0] > MAX_DISCOUNT_DAYS:
        return await message.answer(texts.FAMILY_BAD_DURATION, parse_mode=None)
    days, _ = parsed

    name = _CTRL_RX.sub(" ", " ".join(rest)).strip()[:30]
    if not name:
        return await message.answer(texts.FAMILY_BAD_NAME, parse_mode=None)

    uid = await db.create_family_account(name, message.from_user.id)
    await db.create_subscription(uid, plan, days)
    await app_link.push_sub(uid)
    sub = await db.get_active_subscription(uid)
    await message.answer(
        texts.FAMILY_CREATED.format(name=name, uid=uid, plan_label=_plan_label(plan), end=_fmt(sub["end_date"])),
        parse_mode=None,
    )


@router.message(Command("vincular"))
async def cmd_vincular(message: Message):
    if await _deny(message):
        return
    args = (message.text or "").split()[1:]
    if len(args) != 2 or not args[0].lstrip("-").isdigit() or not app_link.CODE_RX.match(args[1]):
        return await message.answer(texts.FAMILY_LINK_USAGE, parse_mode=None)
    uid = int(args[0])
    fam = await db.get_family_account(uid) if uid < 0 else None
    if not fam:
        return await message.answer(texts.FAMILY_NOT_FOUND, parse_mode=None)
    if not await db.get_active_subscription(uid):
        return await message.answer(texts.FAMILY_LINK_NO_SUB, parse_mode=None)

    res = await app_link.link_app(args[1], uid, fam["name"])
    if res.get("ok"):
        return await message.answer(texts.FAMILY_LINK_OK.format(name=fam["name"]), parse_mode=None)
    text = texts.FAMILY_LINK_EXPIRED if res.get("reason") == "expired" else texts.FAMILY_LINK_ERROR
    await message.answer(text, parse_mode=None)


@router.message(Command("familia"))
async def cmd_familia(message: Message):
    if await _deny(message):
        return
    rows = await db.list_family_accounts()
    if not rows:
        return await message.answer(texts.FAMILY_LIST_EMPTY, parse_mode=None)
    now = int(time.time())
    out = texts.FAMILY_LIST_HEADER
    for r in rows:
        if r["status"] == "active" and r["end_date"] and r["end_date"] > now:
            estado = f"vence {_fmt(r['end_date'])}"
        else:
            estado = "vencida"
        out += texts.FAMILY_LIST_ITEM.format(
            name=r["name"], uid=r["user_id"], plan_label=_plan_label(r["plan"] or "—"), estado=estado
        )
    await message.answer(out, parse_mode=None)


@router.message(Command("renovar_familiar"))
async def cmd_renovar(message: Message):
    if await _deny(message):
        return
    args = (message.text or "").split()[1:]
    if len(args) < 2 or not args[0].lstrip("-").isdigit():
        return await message.answer(texts.FAMILY_RENEW_USAGE, parse_mode=None)
    uid = int(args[0])
    fam = await db.get_family_account(uid) if uid < 0 else None
    if not fam:
        return await message.answer(texts.FAMILY_NOT_FOUND, parse_mode=None)
    parsed = _parse_amount(args[1:])
    if not parsed or parsed[0] > MAX_DISCOUNT_DAYS:
        return await message.answer(texts.FAMILY_BAD_DURATION, parse_mode=None)
    days, shown = parsed
    last = await db.last_subscription(uid)
    if not last:
        return await message.answer(texts.FAMILY_NOT_FOUND, parse_mode=None)

    await db.create_subscription(uid, last["plan"], days)
    await app_link.push_sub(uid)
    sub = await db.get_active_subscription(uid)
    await message.answer(
        texts.FAMILY_RENEWED.format(name=fam["name"], uid=uid, plan_label=_plan_label(sub["plan"]),
                                    shown=shown, end=_fmt(sub["end_date"])),
        parse_mode=None,
    )


@router.message(Command("borrar_familiar"))
async def cmd_borrar(message: Message):
    if await _deny(message):
        return
    args = (message.text or "").split()[1:]
    if len(args) != 1 or not args[0].lstrip("-").isdigit():
        return await message.answer("Uso: /borrar_familiar <ID>", parse_mode=None)
    uid = int(args[0])
    fam = await db.get_family_account(uid) if uid < 0 else None
    if not fam:
        return await message.answer(texts.FAMILY_NOT_FOUND, parse_mode=None)
    await message.answer(
        texts.FAMILY_DELETE_CONFIRM.format(name=fam["name"], uid=uid),
        reply_markup=family_delete_kb(uid), parse_mode=None,
    )


@router.callback_query(F.data == "fam:no")
async def cb_family_no(callback: CallbackQuery):
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NOT_AUTHORIZED, show_alert=True)
        return
    await callback.message.edit_text(texts.FAMILY_DELETE_CANCELLED, reply_markup=None, parse_mode=None)
    await callback.answer()


@router.callback_query(F.data.startswith("fam:del:"))
async def cb_family_delete(callback: CallbackQuery):
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NOT_AUTHORIZED, show_alert=True)
        return
    uid = int(callback.data.split(":")[2])
    fam = await db.get_family_account(uid) if uid < 0 else None
    if not fam:
        await callback.message.edit_text(texts.FAMILY_NOT_FOUND, reply_markup=None, parse_mode=None)
        return await callback.answer()
    while await db.cancel_subscription(uid):   # corta cualquier suscripción activa
        pass
    await db.delete_family_account(uid)
    await app_link.push_sub(uid)               # el Worker la ve vencida: la app deja de entrar
    await callback.message.edit_text(texts.FAMILY_DELETED.format(name=fam["name"]), reply_markup=None, parse_mode=None)
    await callback.answer("🗑 Borrada.")
