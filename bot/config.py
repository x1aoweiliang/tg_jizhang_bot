import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


BOT_TOKEN = os.getenv("BOT_TOKEN", "")
TZ = os.getenv("TZ", "Asia/Shanghai")
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", "data/bot.db")).resolve()


def _fixed_usd_cny_rate() -> float:
    """1 USD = 多少 CNY，默认 6.9，可通过环境变量 USD_CNY_RATE 覆盖。"""
    raw = os.getenv("USD_CNY_RATE", "6.9").strip()
    try:
        v = float(raw)
        return v if v > 0 else 6.9
    except ValueError:
        return 6.9


FIXED_USD_CNY_RATE = _fixed_usd_cny_rate()


def _book_conversation_timeout() -> float | None:
    """记账「等待金额」超时（秒）。0 或空表示不超时。默认 900（15 分钟）。"""
    raw = os.getenv("BOOK_CONVERSATION_TIMEOUT", "900").strip()
    if not raw or raw == "0":
        return None
    try:
        v = float(raw)
        return v if v > 0 else None
    except ValueError:
        return 900.0


BOOK_CONVERSATION_TIMEOUT = _book_conversation_timeout()
