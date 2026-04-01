from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from bot.db import TransactionRow


def format_local_time(iso_utc: str, tz_name: str) -> str:
    s = iso_utc.replace("Z", "+00:00")
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo("UTC"))
    local = dt.astimezone(ZoneInfo(tz_name))
    return local.strftime("%Y-%m-%d %H:%M")


def format_transaction_line(row: TransactionRow, tz_name: str) -> str:
    t = format_local_time(row.created_at, tz_name)
    note = f"\n备注：{row.note}" if row.note else ""
    tag = "「扣除」 " if (row.amount_cny < 0 or row.amount_usd < 0) else ""
    return (
        f"#{row.id} {t}\n"
        f"{tag}人民币：{row.amount_cny:.2f}　美金：{row.amount_usd:.2f}\n"
        f"汇率：1 USD = {row.usd_cny_rate:.4f} CNY{note}"
    )


def format_transaction_confirm(
    *,
    created_iso: str,
    amount_cny: float,
    amount_usd: float,
    usd_cny_rate: float,
    note: str | None,
    tz_name: str,
) -> str:
    t = format_local_time(created_iso, tz_name)
    note_line = f"\n备注：{note}" if note else ""
    head = "已记账（扣除）" if (amount_cny < 0 or amount_usd < 0) else "已记账"
    return (
        f"{head}\n"
        f"时间：{t}\n"
        f"人民币：{amount_cny:.2f}　美金：{amount_usd:.2f}\n"
        f"汇率：1 USD = {usd_cny_rate:.4f} CNY{note_line}"
    )
