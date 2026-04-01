from __future__ import annotations

import re

from telegram import Update
from telegram.ext import ContextTypes

from bot.config import DATABASE_PATH, FIXED_USD_CNY_RATE
from bot.db import get_chat_usd_cny_rate, set_chat_usd_cny_rate
from bot.keyboards import main_menu
from bot.reply_util import REPLY_THREAD

SET_RATE_PATTERN = re.compile(r"^设置汇率\s+(\S+)\s*$", re.UNICODE)


async def cmd_current_rate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.message
    chat = update.effective_chat
    if not msg or not chat:
        return
    rate = await get_chat_usd_cny_rate(DATABASE_PATH, chat.id, FIXED_USD_CNY_RATE)
    await msg.reply_text(
        f"当前对话汇率：1 USD = {rate:.4f} CNY\n"
        "新记账按此换算；历史账单每条仍显示当时汇率。",
        reply_markup=main_menu(),
        **REPLY_THREAD,
    )


async def cmd_set_rate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.message
    chat = update.effective_chat
    if not msg or not msg.text or not chat:
        return
    m = SET_RATE_PATTERN.match(msg.text.strip())
    if not m:
        return
    raw = m.group(1).replace(",", "")
    try:
        v = float(raw)
    except ValueError:
        await msg.reply_text(
            "汇率格式不正确，例如：设置汇率 6.95",
            reply_markup=main_menu(),
            **REPLY_THREAD,
        )
        return
    if v <= 0:
        await msg.reply_text(
            "汇率须为正数。",
            reply_markup=main_menu(),
            **REPLY_THREAD,
        )
        return
    await set_chat_usd_cny_rate(DATABASE_PATH, chat.id, v)
    await msg.reply_text(
        f"已设置本对话汇率为：1 USD = {v:.4f} CNY。\n后续记账将按此计算。",
        reply_markup=main_menu(),
        **REPLY_THREAD,
    )
