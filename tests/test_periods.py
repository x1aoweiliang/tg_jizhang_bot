from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from bot.periods import (
    format_range_caption,
    range_last_n_calendar_days,
    range_this_month,
    range_today,
    range_yesterday,
    resolve_period,
)


def test_format_range_caption():
    assert "今天" in format_range_caption("t")


@pytest.mark.parametrize(
    "fixed_now",
    [
        datetime(2026, 4, 1, 12, 0, 0, tzinfo=UTC),
    ],
)
def test_range_today_yesterday(fixed_now):
    tr = range_today("Asia/Shanghai", fixed_now)
    assert tr.start_utc < tr.end_utc
    tr2 = range_yesterday("Asia/Shanghai", fixed_now)
    assert tr2.start_utc < tr2.end_utc
    assert tr2.end_utc <= tr.start_utc


def test_last_3_calendar_days_boundaries():
    """上海 4/1 当天：近三天 = 3/30、3/31、4/1 三个自然日。"""
    now = datetime(2026, 4, 1, 12, 0, 0, tzinfo=UTC)
    z = ZoneInfo("Asia/Shanghai")
    tr = range_last_n_calendar_days("Asia/Shanghai", 3, now)
    assert tr.start_utc.astimezone(z) == datetime(2026, 3, 30, 0, 0, 0, tzinfo=z)
    assert tr.end_utc.astimezone(z) == datetime(2026, 4, 2, 0, 0, 0, tzinfo=z)


def test_last_7_calendar_days_starts_six_days_before_today():
    now = datetime(2026, 4, 1, 12, 0, 0, tzinfo=UTC)
    z = ZoneInfo("Asia/Shanghai")
    tr = range_last_n_calendar_days("Asia/Shanghai", 7, now)
    assert tr.start_utc.astimezone(z).date() == datetime(2026, 3, 26).date()
    assert tr.end_utc.astimezone(z) == datetime(2026, 4, 2, 0, 0, 0, tzinfo=z)


def test_resolve_period_codes():
    now = datetime(2026, 4, 15, 10, 0, 0, tzinfo=UTC)
    for code in ("t", "y", "3", "7", "m", "30"):
        tr = resolve_period(code, "Asia/Shanghai", now)
        assert tr.start_utc < tr.end_utc


def test_this_month():
    now = datetime(2026, 4, 15, 10, 0, 0, tzinfo=UTC)
    tr = range_this_month("Asia/Shanghai", now)
    z = ZoneInfo("Asia/Shanghai")
    assert tr.start_utc.astimezone(z).month == 4
    assert tr.start_utc.astimezone(z).day == 1
    assert tr.end_utc == now.astimezone(UTC)
