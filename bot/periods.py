"""时间窗：在配置时区下计算自然日；近 N 天为含当日的连续 N 个日历日。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class TimeRange:
    start_utc: datetime
    end_utc: datetime


def get_zone(tz_name: str) -> ZoneInfo:
    return ZoneInfo(tz_name)


def now_in_tz(tz_name: str) -> datetime:
    return datetime.now(get_zone(tz_name))


def _local_day_bounds(tz_name: str, local_date) -> TimeRange:
    z = get_zone(tz_name)
    start_local = datetime(
        local_date.year,
        local_date.month,
        local_date.day,
        tzinfo=z,
    )
    end_local = start_local + timedelta(days=1)
    return TimeRange(
        start_local.astimezone(UTC),
        end_local.astimezone(UTC),
    )


def range_today(tz_name: str, now: datetime | None = None) -> TimeRange:
    z = get_zone(tz_name)
    n = now.astimezone(z) if now else datetime.now(z)
    return _local_day_bounds(tz_name, n.date())


def range_yesterday(tz_name: str, now: datetime | None = None) -> TimeRange:
    z = get_zone(tz_name)
    n = now.astimezone(z) if now else datetime.now(z)
    d = n.date() - timedelta(days=1)
    return _local_day_bounds(tz_name, d)


def range_last_n_calendar_days(
    tz_name: str, n: int, now: datetime | None = None
) -> TimeRange:
    """最近 N 个自然日（含今天）：本地从「今天-(N-1)」日 0 点 到「明天」0 点（左闭右开）。"""
    if n < 1:
        raise ValueError("天数须至少为 1")
    z = get_zone(tz_name)
    n_local = now.astimezone(z) if now else datetime.now(z)
    today = n_local.date()
    start_date = today - timedelta(days=n - 1)
    start_tr = _local_day_bounds(tz_name, start_date)
    end_tr = _local_day_bounds(tz_name, today)
    return TimeRange(start_tr.start_utc, end_tr.end_utc)


def range_this_month(tz_name: str, now: datetime | None = None) -> TimeRange:
    z = get_zone(tz_name)
    n = now.astimezone(z) if now else datetime.now(z)
    start_local = datetime(n.year, n.month, 1, tzinfo=z)
    end_local = n
    return TimeRange(
        start_local.astimezone(UTC),
        end_local.astimezone(UTC),
    )


PERIOD_CODES = {
    "t": "today",
    "y": "yesterday",
    "3": "last_3d",
    "7": "last_7d",
    "m": "this_month",
    "30": "last_30d",
}


def resolve_period(code: str, tz_name: str, now: datetime | None = None) -> TimeRange:
    if code == "t":
        return range_today(tz_name, now)
    if code == "y":
        return range_yesterday(tz_name, now)
    if code == "3":
        return range_last_n_calendar_days(tz_name, 3, now)
    if code == "7":
        return range_last_n_calendar_days(tz_name, 7, now)
    if code == "m":
        return range_this_month(tz_name, now)
    if code == "30":
        return range_last_n_calendar_days(tz_name, 30, now)
    raise ValueError(f"未知的时间范围代码：{code}")


def format_range_caption(code: str) -> str:
    labels = {
        "t": "今天",
        "y": "昨天",
        "3": "近三天（自然日）",
        "7": "近七天（自然日）",
        "m": "本月",
        "30": "近一月（自然日）",
    }
    return labels.get(code, code)
