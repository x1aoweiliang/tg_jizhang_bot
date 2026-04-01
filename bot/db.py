from __future__ import annotations

import aiosqlite
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    chat_type TEXT NOT NULL,
    created_at TEXT NOT NULL,
    note TEXT,
    input_currency TEXT NOT NULL,
    amount_input REAL NOT NULL,
    amount_cny REAL NOT NULL,
    amount_usd REAL NOT NULL,
    usd_cny_rate REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_transactions_chat_time
ON transactions (chat_id, created_at);

CREATE TABLE IF NOT EXISTS chat_settings (
    chat_id INTEGER PRIMARY KEY,
    usd_cny_rate REAL NOT NULL
);
"""


@dataclass
class TransactionRow:
    id: int
    chat_id: int
    chat_type: str
    created_at: str
    note: str | None
    input_currency: str
    amount_input: float
    amount_cny: float
    amount_usd: float
    usd_cny_rate: float


async def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(db_path) as db:
        await db.executescript(SCHEMA)
        await db.commit()


async def get_chat_usd_cny_rate(
    db_path: Path, chat_id: int, default_rate: float
) -> float:
    """每个对话一条汇率；无记录时写入默认值并返回。"""
    async with aiosqlite.connect(db_path) as db:
        cur = await db.execute(
            "SELECT usd_cny_rate FROM chat_settings WHERE chat_id = ?",
            (chat_id,),
        )
        row = await cur.fetchone()
        if row is not None:
            return float(row[0])
        await db.execute(
            "INSERT INTO chat_settings (chat_id, usd_cny_rate) VALUES (?, ?)",
            (chat_id, default_rate),
        )
        await db.commit()
        return default_rate


async def set_chat_usd_cny_rate(db_path: Path, chat_id: int, rate: float) -> None:
    """设置该对话后续记账所用汇率（不影响历史流水）。"""
    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            """
            INSERT INTO chat_settings (chat_id, usd_cny_rate)
            VALUES (?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET usd_cny_rate = excluded.usd_cny_rate
            """,
            (chat_id, rate),
        )
        await db.commit()


async def insert_transaction(
    db_path: Path,
    *,
    chat_id: int,
    chat_type: str,
    note: str | None,
    input_currency: str,
    amount_input: float,
    amount_cny: float,
    amount_usd: float,
    usd_cny_rate: float,
    created_at: datetime | None = None,
) -> int:
    ts = created_at or datetime.now(UTC)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    created_iso = ts.astimezone(UTC).isoformat()
    async with aiosqlite.connect(db_path) as db:
        cur = await db.execute(
            """
            INSERT INTO transactions (
                chat_id, chat_type, created_at, note,
                input_currency, amount_input, amount_cny, amount_usd, usd_cny_rate
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                chat_id,
                chat_type,
                created_iso,
                note,
                input_currency.upper(),
                amount_input,
                amount_cny,
                amount_usd,
                usd_cny_rate,
            ),
        )
        await db.commit()
        return int(cur.lastrowid)


def _row_to_transaction(r: Any) -> TransactionRow:
    return TransactionRow(
        id=r[0],
        chat_id=r[1],
        chat_type=r[2],
        created_at=r[3],
        note=r[4],
        input_currency=r[5],
        amount_input=r[6],
        amount_cny=r[7],
        amount_usd=r[8],
        usd_cny_rate=r[9],
    )


async def list_transactions(
    db_path: Path,
    chat_id: int,
    start_utc_iso: str,
    end_utc_iso: str,
    *,
    limit: int,
    offset: int,
) -> list[TransactionRow]:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT id, chat_id, chat_type, created_at, note,
                   input_currency, amount_input, amount_cny, amount_usd, usd_cny_rate
            FROM transactions
            WHERE chat_id = ? AND created_at >= ? AND created_at < ?
            ORDER BY created_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            (chat_id, start_utc_iso, end_utc_iso, limit, offset),
        )
        rows = await cur.fetchall()
        return [_row_to_transaction(tuple(r)) for r in rows]


async def count_transactions(
    db_path: Path,
    chat_id: int,
    start_utc_iso: str,
    end_utc_iso: str,
) -> int:
    async with aiosqlite.connect(db_path) as db:
        cur = await db.execute(
            """
            SELECT COUNT(*) FROM transactions
            WHERE chat_id = ? AND created_at >= ? AND created_at < ?
            """,
            (chat_id, start_utc_iso, end_utc_iso),
        )
        row = await cur.fetchone()
        return int(row[0]) if row else 0


async def sum_transactions(
    db_path: Path,
    chat_id: int,
    start_utc_iso: str,
    end_utc_iso: str,
) -> tuple[float, float]:
    async with aiosqlite.connect(db_path) as db:
        cur = await db.execute(
            """
            SELECT COALESCE(SUM(amount_cny), 0), COALESCE(SUM(amount_usd), 0)
            FROM transactions
            WHERE chat_id = ? AND created_at >= ? AND created_at < ?
            """,
            (chat_id, start_utc_iso, end_utc_iso),
        )
        row = await cur.fetchone()
        if not row:
            return 0.0, 0.0
        return float(row[0]), float(row[1])
