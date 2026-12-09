"""
database.py
------------
Capa de acceso a datos. Usa SQLite a través de aiosqlite (API asíncrona,
compatible con el loop de eventos de aiogram 3).

Tablas:
    users          -> usuarios que han interactuado con el bot
    subscriptions  -> historial y estado de suscripciones por usuario
    payments       -> historial de pagos (incluye protección anti-duplicados)

La protección contra pagos duplicados se implementa con una restricción
UNIQUE sobre telegram_charge_id: cada pago confirmado por Telegram tiene
un identificador único (telegram_payment_charge_id) que no puede repetirse.
"""

import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Optional

import aiosqlite

from config import DB_PATH


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    username    TEXT,
    first_name  TEXT,
    created_at  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS subscriptions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    plan            TEXT NOT NULL,
    duration_days   INTEGER NOT NULL,
    start_date      INTEGER NOT NULL,
    end_date        INTEGER NOT NULL,
    status          TEXT NOT NULL DEFAULT 'active',   -- active | expired | cancelled
    notified_soon   INTEGER NOT NULL DEFAULT 0,
    created_at      INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS payments (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id                 INTEGER NOT NULL,
    plan                    TEXT NOT NULL,
    duration_days           INTEGER NOT NULL,
    amount_stars            INTEGER NOT NULL,
    telegram_charge_id      TEXT NOT NULL UNIQUE,
    provider_charge_id      TEXT,
    invoice_payload         TEXT,
    status                  TEXT NOT NULL DEFAULT 'completed', -- completed | refunded
    created_at              INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE INDEX IF NOT EXISTS idx_subscriptions_user ON subscriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_subscriptions_status ON subscriptions(status);
CREATE INDEX IF NOT EXISTS idx_payments_user ON payments(user_id);
"""


@dataclass
class Subscription:
    id: int
    user_id: int
    plan: str
    duration_days: int
    start_date: int
    end_date: int
    status: str
    notified_soon: int
    created_at: int


class Database:
    """Wrapper asíncrono sobre aiosqlite con métodos de alto nivel."""

    def __init__(self, path: str = DB_PATH):
        self.path = path

    async def init(self):
        async with aiosqlite.connect(self.path) as db:
            await db.executescript(SCHEMA)
            await db.commit()

    @asynccontextmanager
    async def _conn(self):
        db = await aiosqlite.connect(self.path)
        db.row_factory = aiosqlite.Row
        try:
            yield db
        finally:
            await db.close()

    # ------------------------------------------------------------------
    # Usuarios
    # ------------------------------------------------------------------
    async def upsert_user(self, user_id: int, username: Optional[str], first_name: Optional[str]):
        async with self._conn() as db:
            await db.execute(
                """
                INSERT INTO users (user_id, username, first_name, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = excluded.username,
                    first_name = excluded.first_name
                """,
                (user_id, username, first_name, int(time.time())),
            )
            await db.commit()

    async def count_users(self) -> int:
        async with self._conn() as db:
            cur = await db.execute("SELECT COUNT(*) AS c FROM users")
            row = await cur.fetchone()
            return row["c"]

    # ------------------------------------------------------------------
    # Suscripciones
    # ------------------------------------------------------------------
    async def get_active_subscription(self, user_id: int) -> Optional[aiosqlite.Row]:
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT * FROM subscriptions
                WHERE user_id = ? AND status = 'active'
                ORDER BY end_date DESC
                LIMIT 1
                """,
                (user_id,),
            )
            return await cur.fetchone()

    async def create_subscription(
        self, user_id: int, plan: str, duration_days: int
    ) -> int:
        """
        Crea una nueva suscripción activa. Si el usuario ya tenía una
        suscripción activa, esta se marca como reemplazada/expirada antes
        de crear la nueva, y la nueva fecha de inicio se calcula a partir
        del vencimiento anterior si todavía era válido (acumula tiempo).
        """
        now = int(time.time())
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT * FROM subscriptions
                WHERE user_id = ? AND status = 'active'
                ORDER BY end_date DESC LIMIT 1
                """,
                (user_id,),
            )
            current = await cur.fetchone()

            start_date = now
            if current and current["end_date"] > now:
                # Si ya tiene tiempo activo, se acumula al final del actual
                start_date = current["end_date"]
                await db.execute(
                    "UPDATE subscriptions SET status = 'expired' WHERE id = ?",
                    (current["id"],),
                )

            end_date = start_date + duration_days * 86400

            cur2 = await db.execute(
                """
                INSERT INTO subscriptions
                    (user_id, plan, duration_days, start_date, end_date, status, notified_soon, created_at)
                VALUES (?, ?, ?, ?, ?, 'active', 0, ?)
                """,
                (user_id, plan, duration_days, start_date, end_date, now),
            )
            await db.commit()
            return cur2.lastrowid

    async def cancel_subscription(self, user_id: int) -> bool:
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT id FROM subscriptions WHERE user_id = ? AND status = 'active'",
                (user_id,),
            )
            row = await cur.fetchone()
            if not row:
                return False
            await db.execute(
                "UPDATE subscriptions SET status = 'cancelled' WHERE id = ?",
                (row["id"],),
            )
            await db.commit()
            return True

    async def get_subscriptions_expiring_soon(self, threshold_ts: int):
        """Activas, no canceladas, que vencen antes de threshold_ts y no notificadas aún."""
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT * FROM subscriptions
                WHERE status = 'active'
                  AND notified_soon = 0
                  AND end_date <= ?
                  AND end_date > ?
                """,
                (threshold_ts, int(time.time())),
            )
            return await cur.fetchall()

    async def mark_notified_soon(self, sub_id: int):
        async with self._conn() as db:
            await db.execute(
                "UPDATE subscriptions SET notified_soon = 1 WHERE id = ?", (sub_id,)
            )
            await db.commit()

    async def get_expired_active_subscriptions(self):
        """Suscripciones que figuran como 'active' pero ya vencieron (end_date pasado)."""
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT * FROM subscriptions
                WHERE status = 'active' AND end_date <= ?
                """,
                (int(time.time()),),
            )
            return await cur.fetchall()

    async def expire_subscription(self, sub_id: int):
        async with self._conn() as db:
            await db.execute(
                "UPDATE subscriptions SET status = 'expired' WHERE id = ?", (sub_id,)
            )
            await db.commit()

    async def count_active_subscriptions(self) -> int:
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT COUNT(*) AS c FROM subscriptions WHERE status = 'active'"
            )
            row = await cur.fetchone()
            return row["c"]

    async def count_subscriptions_by_plan(self):
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT plan, COUNT(*) AS c
                FROM subscriptions
                WHERE status = 'active'
                GROUP BY plan
                """
            )
            return await cur.fetchall()

    # ------------------------------------------------------------------
    # Pagos
    # ------------------------------------------------------------------
    async def payment_exists(self, telegram_charge_id: str) -> bool:
        """Protección anti-duplicados: comprueba si ya procesamos este cargo."""
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT 1 FROM payments WHERE telegram_charge_id = ?",
                (telegram_charge_id,),
            )
            row = await cur.fetchone()
            return row is not None

    async def record_payment(
        self,
        user_id: int,
        plan: str,
        duration_days: int,
        amount_stars: int,
        telegram_charge_id: str,
        provider_charge_id: Optional[str],
        invoice_payload: str,
    ) -> bool:
        """
        Inserta el pago. Devuelve False si el telegram_charge_id ya existía
        (pago duplicado, no se procesa de nuevo), True si se insertó.
        """
        try:
            async with self._conn() as db:
                await db.execute(
                    """
                    INSERT INTO payments
                        (user_id, plan, duration_days, amount_stars,
                         telegram_charge_id, provider_charge_id, invoice_payload,
                         status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'completed', ?)
                    """,
                    (
                        user_id,
                        plan,
                        duration_days,
                        amount_stars,
                        telegram_charge_id,
                        provider_charge_id,
                        invoice_payload,
                        int(time.time()),
                    ),
                )
                await db.commit()
                return True
        except aiosqlite.IntegrityError:
            # telegram_charge_id duplicado -> ya se procesó este pago antes
            return False

    async def get_payment_history(self, user_id: int, limit: int = 10):
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT * FROM payments
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            )
            return await cur.fetchall()

    async def total_revenue(self) -> int:
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT COALESCE(SUM(amount_stars), 0) AS total FROM payments WHERE status = 'completed'"
            )
            row = await cur.fetchone()
            return row["total"]

    async def revenue_by_plan(self):
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT plan, COALESCE(SUM(amount_stars), 0) AS total, COUNT(*) AS c
                FROM payments
                WHERE status = 'completed'
                GROUP BY plan
                """
            )
            return await cur.fetchall()

    async def count_payments(self) -> int:
        async with self._conn() as db:
            cur = await db.execute("SELECT COUNT(*) AS c FROM payments")
            row = await cur.fetchone()
            return row["c"]


# Instancia única (singleton) usada por todo el bot
db = Database()
