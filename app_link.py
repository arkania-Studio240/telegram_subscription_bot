"""
app_link.py
-------------
Conecta el bot con la app ZaplazTV a través del Worker de Cloudflare.

- link_app(): cuando alguien envía /start CODIGO, vincula ese dispositivo
  con su cuenta de Telegram.
- push_sub(): cada vez que una suscripción se activa, cancela o vence,
  avisa al Worker la nueva fecha de vencimiento.
- sync_all(): al arrancar, envía todas las suscripciones activas (por si
  el bot estuvo apagado).

Solo hace peticiones SALIENTES, así que funciona igual en Termux o en un VPS.
Si APP_API_URL no está configurado, todo esto se desactiva sin romper el bot.
"""

import logging
import re

import aiohttp
import aiosqlite

from config import APP_API_URL, APP_API_SECRET, DB_PATH
from database import db

logger = logging.getLogger(__name__)
CODE_RX = re.compile(r"^[A-Za-z0-9]{6}$")


def enabled() -> bool:
    return bool(APP_API_URL and APP_API_SECRET)


async def _post(path: str, payload: dict) -> dict:
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as s:
        async with s.post(APP_API_URL.rstrip("/") + path, json=payload,
                          headers={"x-api-secret": APP_API_SECRET}) as r:
            data = await r.json(content_type=None)
            if r.status == 403:
                logger.warning("APP: el Worker rechazó la clave (403). APP_API_SECRET no coincide con API_SECRET de Cloudflare.")
            elif r.status >= 400:
                logger.warning("APP: el Worker %s respondió %s: %s", path, r.status, data)
            return data or {}


async def _end_of(user_id: int) -> tuple[int, str]:
    sub = await db.get_active_subscription(user_id)
    return (sub["end_date"], sub["plan"]) if sub else (0, "")


async def link_app(code: str, user_id: int, name: str) -> dict:
    """Devuelve {'ok': True} o {'ok': False, 'reason': 'expired' | 'error'}."""
    if not enabled():
        logger.warning("APP: faltan APP_API_URL o APP_API_SECRET en las variables del bot.")
        return {"ok": False, "reason": "error"}
    end, plan = await _end_of(user_id)
    try:
        return await _post("/bot/link", {"code": code.upper(), "uid": str(user_id),
                                         "name": name, "end": end, "plan": plan})
    except Exception as exc:
        logger.warning("APP: no se pudo conectar con el Worker (%s): %s", APP_API_URL, exc)
        return {"ok": False, "reason": "error"}


async def push_sub(user_id: int) -> None:
    if not enabled():
        return
    end, plan = await _end_of(user_id)
    try:
        await _post("/bot/sub", {"uid": str(user_id), "end": end, "plan": plan})
    except Exception as exc:
        logger.warning("No se pudo sincronizar la suscripción de %s: %s", user_id, exc)


async def sync_all() -> None:
    if not enabled():
        return
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cur = await conn.execute(
            "SELECT user_id, MAX(end_date) AS end_date, plan FROM subscriptions "
            "WHERE status = 'active' GROUP BY user_id")
        rows = await cur.fetchall()
    items = [{"uid": str(r["user_id"]), "end": r["end_date"], "plan": r["plan"]} for r in rows]
    for i in range(0, len(items), 50):
        try:
            await _post("/bot/sync", {"items": items[i:i + 50]})
        except Exception as exc:
            logger.warning("Sincronización inicial fallida: %s", exc)
            return
    logger.info("App ZaplazTV: %d suscripciones activas sincronizadas.", len(items))
