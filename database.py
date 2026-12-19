"""
database.py
------------
Capa de acceso a datos. Usa SQLite a través de aiosqlite (API asíncrona,
compatible con el loop de eventos de aiogram 3).

Tablas:
    users             -> usuarios que han interactuado con el bot
    subscriptions     -> historial y estado de suscripciones por usuario
    pending_payments  -> comprobantes de transferencia subidos por el
                         usuario, a la espera de revisión por un admin
    payments          -> historial de pagos ya APROBADOS por un admin

El pago se realiza por transferencia manual (banco, Yape, Plin, PayPal,
etc.) fuera del bot. El usuario sube un comprobante (foto/documento), que
queda en 'pending_payments' con estado 'pending'. Un administrador lo
aprueba o rechaza desde Telegram; solo al aprobar se crea un registro en
'payments' y se activa la suscripción. La restricción UNIQUE sobre
pending_payments.id referenciado en payments.pending_payment_id evita que
un mismo comprobante se procese (apruebe) más de una vez, incluso si dos
administradores pulsan "Aprobar" casi al mismo tiempo.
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

CREATE TABLE IF NOT EXISTS pending_payments (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id             INTEGER NOT NULL,
    plan                TEXT NOT NULL,
    duration_days       INTEGER NOT NULL,
    amount              INTEGER NOT NULL,
    proof_file_id       TEXT NOT NULL,
    proof_type          TEXT NOT NULL,   -- photo | document
    status              TEXT NOT NULL DEFAULT 'pending', -- pending | approved | rejected
    admin_id            INTEGER,
    created_at          INTEGER NOT NULL,
    resolved_at         INTEGER,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS payments (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id                 INTEGER NOT NULL,
    plan                    TEXT NOT NULL,
    duration_days           INTEGER NOT NULL,
    amount                  INTEGER NOT NULL,
    pending_payment_id      INTEGER NOT NULL UNIQUE,
    approved_by_admin_id    INTEGER NOT NULL,
    status                  TEXT NOT NULL DEFAULT 'completed', -- completed | refunded
    created_at              INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (pending_payment_id) REFERENCES pending_payments(id)
);

CREATE TABLE IF NOT EXISTS admin_adjustments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    subscription_id INTEGER NOT NULL,
    admin_id        INTEGER NOT NULL,
    delta_seconds   INTEGER NOT NULL,   -- negativo = tiempo descontado
    old_end         INTEGER NOT NULL,
    new_end         INTEGER NOT NULL,
    created_at      INTEGER NOT NULL
);

-- Cuentas familiares: las crea un admin para su gente. Cada una tiene un user_id
-- NEGATIVO inventado (los de Telegram son siempre positivos), su propia suscripción
-- y sus propios dispositivos en la app, totalmente separada de las demás.
CREATE TABLE IF NOT EXISTS family_accounts (
    user_id     INTEGER PRIMARY KEY,   -- negativo
    name        TEXT NOT NULL,
    owner_id    INTEGER NOT NULL,      -- admin que la creó (recibe los avisos de vencimiento)
    deleted     INTEGER NOT NULL DEFAULT 0,
    created_at  INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_subscriptions_user ON subscriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_subscriptions_status ON subscriptions(status);
CREATE INDEX IF NOT EXISTS idx_payments_user ON payments(user_id);
CREATE INDEX IF NOT EXISTS idx_pending_user ON pending_payments(user_id);
CREATE INDEX IF NOT EXISTS idx_pending_status ON pending_payments(status);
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
            cur = await db.execute("SELECT COUNT(*) AS c FROM users WHERE user_id > 0")
            row = await cur.fetchone()
            return row["c"]

    async def find_user(self, ref: str) -> Optional[aiosqlite.Row]:
        """Busca un usuario por ID numérico o por @username (sin distinguir mayúsculas)."""
        ref = ref.strip()
        async with self._conn() as db:
            if ref.lstrip("-").isdigit():
                cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (int(ref),))
            else:
                cur = await db.execute(
                    "SELECT * FROM users WHERE LOWER(username) = LOWER(?)", (ref.lstrip("@"),)
                )
            return await cur.fetchone()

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

    async def adjust_subscription_time(
        self, user_id: int, delta_seconds: int, admin_id: int
    ) -> Optional[dict]:
        """
        Suma (delta > 0) o descuenta (delta < 0) tiempo a la suscripción
        activa del usuario. Si el nuevo vencimiento ya pasó, la
        suscripción queda como 'expired'. Devuelve None si el usuario no
        tiene una suscripción activa; si no, un dict con old_end, new_end,
        plan y expired (bool).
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
            sub = await cur.fetchone()
            if not sub:
                return None

            old_end = sub["end_date"]
            new_end = old_end + delta_seconds
            expired = new_end <= now
            await db.execute(
                """
                UPDATE subscriptions
                SET end_date = ?, status = ?, notified_soon = 0
                WHERE id = ?
                """,
                (new_end, "expired" if expired else "active", sub["id"]),
            )
            await db.execute(
                """
                INSERT INTO admin_adjustments
                    (user_id, subscription_id, admin_id, delta_seconds, old_end, new_end, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, sub["id"], admin_id, delta_seconds, old_end, new_end, now),
            )
            await db.commit()
            return {"old_end": old_end, "new_end": new_end, "plan": sub["plan"], "expired": expired}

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
                "SELECT COUNT(*) AS c FROM subscriptions WHERE status = 'active' AND user_id > 0"
            )
            row = await cur.fetchone()
            return row["c"]

    async def count_subscriptions_by_plan(self):
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT plan, COUNT(*) AS c
                FROM subscriptions
                WHERE status = 'active' AND user_id > 0
                GROUP BY plan
                """
            )
            return await cur.fetchall()

    # ------------------------------------------------------------------
    # Cuentas familiares (creadas por un admin)
    # ------------------------------------------------------------------
    async def create_family_account(self, name: str, owner_id: int) -> int:
        """Crea la cuenta y devuelve su user_id (negativo, nunca se reutiliza)."""
        now = int(time.time())
        async with self._conn() as db:
            cur = await db.execute("SELECT COALESCE(MIN(user_id), 0) - 1 AS n FROM family_accounts")
            uid = (await cur.fetchone())["n"]
            await db.execute(
                "INSERT INTO family_accounts (user_id, name, owner_id, created_at) VALUES (?, ?, ?, ?)",
                (uid, name, owner_id, now),
            )
            await db.execute(
                "INSERT INTO users (user_id, username, first_name, created_at) VALUES (?, NULL, ?, ?)",
                (uid, name, now),
            )
            await db.commit()
            return uid

    async def get_family_account(self, user_id: int) -> Optional[aiosqlite.Row]:
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT * FROM family_accounts WHERE user_id = ? AND deleted = 0", (user_id,)
            )
            return await cur.fetchone()

    async def list_family_accounts(self):
        """Cuentas familiares vivas con su última suscripción (activa o no)."""
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT f.user_id, f.name, f.owner_id, f.created_at,
                       (SELECT plan FROM subscriptions s WHERE s.user_id = f.user_id
                        ORDER BY s.end_date DESC LIMIT 1) AS plan,
                       (SELECT end_date FROM subscriptions s WHERE s.user_id = f.user_id
                        ORDER BY s.end_date DESC LIMIT 1) AS end_date,
                       (SELECT status FROM subscriptions s WHERE s.user_id = f.user_id
                        ORDER BY s.end_date DESC LIMIT 1) AS status
                FROM family_accounts f WHERE f.deleted = 0 ORDER BY f.created_at
                """
            )
            return await cur.fetchall()

    async def last_subscription(self, user_id: int) -> Optional[aiosqlite.Row]:
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT * FROM subscriptions WHERE user_id = ? ORDER BY end_date DESC LIMIT 1",
                (user_id,),
            )
            return await cur.fetchone()

    async def delete_family_account(self, user_id: int):
        async with self._conn() as db:
            await db.execute("UPDATE family_accounts SET deleted = 1 WHERE user_id = ?", (user_id,))
            await db.commit()

    async def count_family_active(self) -> int:
        async with self._conn() as db:
            cur = await db.execute(
                """SELECT COUNT(*) AS c FROM subscriptions s
                   JOIN family_accounts f ON f.user_id = s.user_id AND f.deleted = 0
                   WHERE s.status = 'active'"""
            )
            return (await cur.fetchone())["c"]

    # ------------------------------------------------------------------
    # Comprobantes de pago pendientes (transferencia manual)
    # ------------------------------------------------------------------
    async def get_pending_request(self, user_id: int) -> Optional[aiosqlite.Row]:
        """Devuelve el comprobante en estado 'pending' del usuario, si existe."""
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT * FROM pending_payments
                WHERE user_id = ? AND status = 'pending'
                ORDER BY created_at DESC LIMIT 1
                """,
                (user_id,),
            )
            return await cur.fetchone()

    async def create_pending_payment(
        self,
        user_id: int,
        plan: str,
        duration_days: int,
        amount: int,
        proof_file_id: str,
        proof_type: str,
    ) -> int:
        async with self._conn() as db:
            cur = await db.execute(
                """
                INSERT INTO pending_payments
                    (user_id, plan, duration_days, amount, proof_file_id,
                     proof_type, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (user_id, plan, duration_days, amount, proof_file_id, proof_type, int(time.time())),
            )
            await db.commit()
            return cur.lastrowid

    async def withdraw_pending(self, user_id: int) -> Optional[aiosqlite.Row]:
        """El usuario retira su comprobante pendiente (para cancelar o reemplazarlo).
        Devuelve la solicitud retirada, o None si no había ninguna."""
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT * FROM pending_payments WHERE user_id = ? AND status = 'pending' "
                "ORDER BY created_at DESC LIMIT 1", (user_id,))
            row = await cur.fetchone()
            if not row:
                return None
            await db.execute(
                "UPDATE pending_payments SET status = 'withdrawn', resolved_at = ? "
                "WHERE user_id = ? AND status = 'pending'", (int(time.time()), user_id))
            await db.commit()
            return row

    async def list_pending_payments(self, limit: int = 20):
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT p.*, u.username, u.first_name FROM pending_payments p
                LEFT JOIN users u ON u.user_id = p.user_id
                WHERE p.status = 'pending' ORDER BY p.created_at ASC LIMIT ?
                """, (limit,))
            return await cur.fetchall()

    async def get_pending_payment_by_id(self, pending_id: int) -> Optional[aiosqlite.Row]:
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT * FROM pending_payments WHERE id = ?", (pending_id,)
            )
            return await cur.fetchone()

    async def approve_pending_payment(self, pending_id: int, admin_id: int) -> bool:
        """
        Aprueba un comprobante: lo marca como 'approved' y crea el registro
        definitivo en 'payments'. Devuelve False si el comprobante ya no
        estaba en estado 'pending' (evita doble aprobación por dos admins).
        """
        now = int(time.time())
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT * FROM pending_payments WHERE id = ? AND status = 'pending'",
                (pending_id,),
            )
            pending = await cur.fetchone()
            if not pending:
                return False

            await db.execute(
                """
                UPDATE pending_payments
                SET status = 'approved', admin_id = ?, resolved_at = ?
                WHERE id = ?
                """,
                (admin_id, now, pending_id),
            )
            try:
                await db.execute(
                    """
                    INSERT INTO payments
                        (user_id, plan, duration_days, amount,
                         pending_payment_id, approved_by_admin_id, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, 'completed', ?)
                    """,
                    (
                        pending["user_id"],
                        pending["plan"],
                        pending["duration_days"],
                        pending["amount"],
                        pending_id,
                        admin_id,
                        now,
                    ),
                )
            except aiosqlite.IntegrityError:
                # Ya existía un pago para este pending_payment_id (carrera
                # entre dos admins aprobando a la vez): no duplicar.
                await db.rollback()
                return False

            await db.commit()
            return True

    async def reject_pending_payment(self, pending_id: int, admin_id: int) -> bool:
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT id FROM pending_payments WHERE id = ? AND status = 'pending'",
                (pending_id,),
            )
            row = await cur.fetchone()
            if not row:
                return False
            await db.execute(
                """
                UPDATE pending_payments
                SET status = 'rejected', admin_id = ?, resolved_at = ?
                WHERE id = ?
                """,
                (admin_id, int(time.time()), pending_id),
            )
            await db.commit()
            return True

    # ------------------------------------------------------------------
    # Pagos aprobados (historial)
    # ------------------------------------------------------------------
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
                "SELECT COALESCE(SUM(amount), 0) AS total FROM payments WHERE status = 'completed'"
            )
            row = await cur.fetchone()
            return row["total"]

    async def revenue_by_plan(self):
        async with self._conn() as db:
            cur = await db.execute(
                """
                SELECT plan, COALESCE(SUM(amount), 0) AS total, COUNT(*) AS c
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

    async def is_first_time_buyer(self, user_id: int) -> bool:
        """
        True si el usuario NUNCA tuvo un pago aprobado antes. Se usa para
        aplicar el descuento del primer mes una única vez por usuario.
        """
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT 1 FROM payments WHERE user_id = ? LIMIT 1", (user_id,)
            )
            row = await cur.fetchone()
            return row is None

    async def count_pending_payments(self) -> int:
        async with self._conn() as db:
            cur = await db.execute(
                "SELECT COUNT(*) AS c FROM pending_payments WHERE status = 'pending'"
            )
            row = await cur.fetchone()
            return row["c"]


# Instancia única (singleton) usada por todo el bot
db = Database()
