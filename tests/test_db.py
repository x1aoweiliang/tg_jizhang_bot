import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bot.db import (
    count_transactions,
    get_chat_usd_cny_rate,
    init_db,
    insert_transaction,
    list_transactions,
    set_chat_usd_cny_rate,
    sum_transactions,
)


@pytest.fixture
async def db_path():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.db"
        await init_db(p)
        yield p


@pytest.mark.asyncio
async def test_insert_list_sum(db_path):
    t0 = datetime(2026, 4, 1, 8, 0, 0, tzinfo=UTC)
    await insert_transaction(
        db_path,
        chat_id=1,
        chat_type="private",
        note="a",
        input_currency="CNY",
        amount_input=100,
        amount_cny=100,
        amount_usd=100 / 7,
        usd_cny_rate=7.0,
        created_at=t0,
    )
    start = "2026-04-01T00:00:00+00:00"
    end = "2026-04-02T00:00:00+00:00"
    n = await count_transactions(db_path, 1, start, end)
    assert n == 1
    rows = await list_transactions(db_path, 1, start, end, limit=10, offset=0)
    assert len(rows) == 1
    assert rows[0].amount_cny == 100
    sc, su = await sum_transactions(db_path, 1, start, end)
    assert sc == 100
    assert abs(su - 100 / 7) < 1e-6


@pytest.mark.asyncio
async def test_chat_usd_cny_rate_default_and_set(db_path):
    r0 = await get_chat_usd_cny_rate(db_path, 99, 6.9)
    assert abs(r0 - 6.9) < 1e-9
    r1 = await get_chat_usd_cny_rate(db_path, 99, 6.9)
    assert abs(r1 - 6.9) < 1e-9
    await set_chat_usd_cny_rate(db_path, 99, 6.95)
    r2 = await get_chat_usd_cny_rate(db_path, 99, 6.9)
    assert abs(r2 - 6.95) < 1e-9


@pytest.mark.asyncio
async def test_chat_rate_different_chats(db_path):
    await set_chat_usd_cny_rate(db_path, 1, 7.0)
    await set_chat_usd_cny_rate(db_path, 2, 7.1)
    assert abs(await get_chat_usd_cny_rate(db_path, 1, 6.9) - 7.0) < 1e-9
    assert abs(await get_chat_usd_cny_rate(db_path, 2, 6.9) - 7.1) < 1e-9
