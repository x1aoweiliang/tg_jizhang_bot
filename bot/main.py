from __future__ import annotations

import logging
import sys
from pathlib import Path

# 支持 `python bot/main.py`：项目根目录需在 sys.path 中才能 import bot
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from telegram import Update
from telegram.error import Conflict
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from bot.config import BOT_TOKEN, DATABASE_PATH
from bot.db import init_db
from bot.handlers.book import cmd_text_direct_book, conv_handler
from bot.handlers.menu import callback_router, cmd_start, cmd_text_bill_stat
from bot.handlers.rate_cmd import cmd_current_rate, cmd_set_rate

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def _post_init(app: Application) -> None:
    await init_db(DATABASE_PATH)
    logger.info("Database ready at %s", DATABASE_PATH)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """轮询冲突等常见错误单独降级日志，避免刷屏 traceback。"""
    err = context.error
    if isinstance(err, Conflict):
        logger.warning(
            "getUpdates 409 Conflict：同一 BOT_TOKEN 只能有一个长轮询。"
            "请关掉重复的终端/进程或云上旧实例；若曾用 webhook，需先 deleteWebhook。"
        )
        return
    logger.error("未处理的机器人错误", exc_info=err)


def main() -> None:
    if not BOT_TOKEN:
        logger.error("请设置环境变量 BOT_TOKEN")
        sys.exit(1)
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(_post_init)
        .build()
    )
    # group=-1：优先于按钮记账对话；直记/账单/统计/汇率互不抢解析
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.Regex(r"^当前汇率\s*$"),
            cmd_current_rate,
        ),
        group=-1,
    )
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.Regex(r"^设置汇率\s+\S+\s*$"),
            cmd_set_rate,
        ),
        group=-1,
    )
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.Regex(r"^记账\s+\S+\s+.+$"),
            cmd_text_direct_book,
        ),
        group=-1,
    )
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.Regex(r"^(账单|统计)\s*(.+)$"),
            cmd_text_bill_stat,
        ),
        group=-1,
    )
    app.add_handler(conv_handler)
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("menu", cmd_start))
    app.add_handler(CallbackQueryHandler(callback_router))
    app.add_error_handler(on_error)
    logger.info("开始轮询（请勿同时再启动一个相同 TOKEN 的实例）…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
