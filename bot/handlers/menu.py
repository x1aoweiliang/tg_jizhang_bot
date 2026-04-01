from __future__ import annotations

import logging
import re
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import BadRequest
from telegram.ext import ContextTypes

from bot.config import DATABASE_PATH, TZ
from bot.db import count_transactions, list_transactions, sum_transactions
from bot.formatting import format_transaction_line
from bot.keyboards import (
    bill_period_menu,
    bill_pagination_keyboard,
    book_currency_menu,
    main_menu,
    stat_period_menu,
    with_main_menu,
)
from bot.periods import format_range_caption, resolve_period
from bot.reply_util import REPLY_THREAD

logger = logging.getLogger(__name__)

PAGE_SIZE = 10

STAT_PATTERN = re.compile(r"^stat:(t|y|3|7|m|30)$")
BILL_PATTERN = re.compile(r"^bill:([^:]+):(\d+)$")

# 文本指令中的时间范围 → 内部 period code
TEXT_PERIOD_TO_CODE: dict[str, str] = {
    "今天": "t",
    "昨天": "y",
    "近三天": "3",
    "近七天": "7",
    "本月": "m",
    "近一月": "30",
    "近3天": "3",
    "近7天": "7",
    "近30天": "30",
}

TEXT_BILL_STAT_PATTERN = re.compile(r"^(账单|统计)\s*(.+)\s*$")

TEXT_PERIOD_HINT = "今天、昨天、近三天、近七天、本月、近一月"


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(
        "记账机器人 · 主菜单\n私聊为个人账本，群内为共享账本。\n"
        "下方按钮会一直可用，不必反复发送 /start。\n"
        "也可直接发文字，例如：账单 今天、统计 本月、记账 人民币 200、记账 人民币 -100（扣除）、记账 美金 10 咖啡。\n"
        "汇率：发「当前汇率」查看；发「设置汇率 6.95」修改本对话汇率（仅影响之后新记账）。",
        reply_markup=main_menu(),
        **REPLY_THREAD,
    )


async def _safe_edit(q, text: str, reply_markup=None) -> None:
    try:
        await q.edit_message_text(text, reply_markup=reply_markup)
    except BadRequest as e:
        if "message is not modified" in str(e).lower():
            return
        logger.warning("edit_message_text failed: %s", e)
        await q.message.reply_text(
            text, reply_markup=reply_markup, **REPLY_THREAD
        )


async def render_stat(chat_id: int, code: str) -> tuple[str, InlineKeyboardMarkup]:
    try:
        tr = resolve_period(code, TZ)
    except ValueError:
        return "无效的时间范围", stat_period_menu()
    start_iso = tr.start_utc.isoformat()
    end_iso = tr.end_utc.isoformat()
    total_cny, total_usd = await sum_transactions(
        DATABASE_PATH, chat_id, start_iso, end_iso
    )
    n = await count_transactions(DATABASE_PATH, chat_id, start_iso, end_iso)
    cap = format_range_caption(code)
    text = (
        f"统计 · {cap}\n\n"
        f"人民币合计：{total_cny:.2f}\n"
        f"美金合计：{total_usd:.2f}\n"
        f"条数：{n}"
    )
    markup = with_main_menu(
        InlineKeyboardMarkup(
            [[InlineKeyboardButton("返回", callback_data="menu:stat")]]
        )
    )
    return text, markup


async def render_bill(chat_id: int, period: str, page: int) -> tuple[str, InlineKeyboardMarkup]:
    try:
        tr = resolve_period(period, TZ)
    except ValueError:
        return "无效的时间范围", bill_period_menu()
    start_iso = tr.start_utc.isoformat()
    end_iso = tr.end_utc.isoformat()
    total = await count_transactions(DATABASE_PATH, chat_id, start_iso, end_iso)
    if total == 0:
        cap = format_range_caption(period)
        markup = with_main_menu(
            InlineKeyboardMarkup(
                [[InlineKeyboardButton("返回", callback_data="menu:bill")]]
            )
        )
        return f"账单 · {cap}\n\n暂无记录。", markup

    offset = page * PAGE_SIZE
    rows = await list_transactions(
        DATABASE_PATH,
        chat_id,
        start_iso,
        end_iso,
        limit=PAGE_SIZE,
        offset=offset,
    )
    cap = format_range_caption(period)
    lines = [f"账单 · {cap}（第 {page + 1} 页，共 {total} 条）\n"]
    for r in rows:
        lines.append(format_transaction_line(r, TZ))
        lines.append("—" * 12)
    text = "\n".join(lines).rstrip("—" * 12 + "\n")
    if len(text) > 4000:
        text = text[:3990] + "\n…"

    has_prev = page > 0
    has_next = offset + len(rows) < total
    markup = bill_pagination_keyboard(period, page, has_prev, has_next)
    return text, markup


async def cmd_text_bill_stat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """文本指令：账单 今天 / 统计 本月 等（回复触发消息）。"""
    msg = update.message
    if not msg or not msg.text:
        return
    m = TEXT_BILL_STAT_PATTERN.match(msg.text.strip())
    if not m:
        return
    kind, period_raw = m.group(1), m.group(2).strip()
    if not period_raw:
        await msg.reply_text(
            f"请写明时间范围，例如：{kind} 今天\n可选：{TEXT_PERIOD_HINT}",
            reply_markup=main_menu(),
            **REPLY_THREAD,
        )
        return
    code = TEXT_PERIOD_TO_CODE.get(period_raw)
    if not code:
        await msg.reply_text(
            f"未识别「{period_raw}」。可选：{TEXT_PERIOD_HINT}",
            reply_markup=main_menu(),
            **REPLY_THREAD,
        )
        return
    chat = update.effective_chat
    if not chat:
        return
    if kind == "统计":
        text, markup = await render_stat(chat.id, code)
    else:
        text, markup = await render_bill(chat.id, code, page=0)
    await msg.reply_text(text, reply_markup=markup, **REPLY_THREAD)


async def process_callback_query(q, context: ContextTypes.DEFAULT_TYPE, data: str) -> None:
    """处理内联按钮逻辑（不含 answer）。"""
    if data == "menu:main":
        await _safe_edit(q, "主菜单", main_menu())
        return
    if data == "menu:bill":
        await _safe_edit(q, "账单 · 选择时间范围", bill_period_menu())
        return
    if data == "menu:stat":
        await _safe_edit(q, "统计 · 选择时间范围（汇总账单金额）", stat_period_menu())
        return
    if data == "menu:book":
        await _safe_edit(q, "记账 · 选择币种", book_currency_menu())
        return

    m_stat = STAT_PATTERN.match(data)
    if m_stat:
        code = m_stat.group(1)
        await _send_stat(q, code)
        return

    m_bill = BILL_PATTERN.match(data)
    if m_bill:
        period = m_bill.group(1)
        page = int(m_bill.group(2))
        await _send_bill(q, period, page)
        return


async def callback_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if not q or not q.data:
        return
    await q.answer()
    await process_callback_query(q, context, q.data)


async def _send_stat(q, code: str) -> None:
    chat = q.message.chat
    text, markup = await render_stat(chat.id, code)
    await _safe_edit(q, text, markup)


async def _send_bill(q, period: str, page: int) -> None:
    chat = q.message.chat
    text, markup = await render_bill(chat.id, period, page)
    await _safe_edit(q, text, markup)
