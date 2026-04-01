from __future__ import annotations

import logging
import re
from datetime import UTC, datetime

from telegram import ReplyParameters, Update
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    TypeHandler,
    filters,
)

from bot.config import BOOK_CONVERSATION_TIMEOUT, DATABASE_PATH, FIXED_USD_CNY_RATE, TZ
from bot.db import get_chat_usd_cny_rate, insert_transaction
from bot.formatting import format_transaction_confirm
from bot.fx import convert_amounts
from bot.handlers.menu import cmd_start, process_callback_query
from bot.keyboards import book_amount_prompt_keyboard, main_menu
from bot.reply_util import REPLY_THREAD

logger = logging.getLogger(__name__)

WAIT_AMOUNT = 1

BOOK_TEXT_PATTERN = re.compile(r"^记账\s+(\S+)\s+(.+)$", re.UNICODE)

TEXT_BOOK_CURRENCY: dict[str, str] = {
    "人民币": "CNY",
    "美金": "USD",
    "美元": "USD",
    "CNY": "CNY",
    "USD": "USD",
    "cny": "CNY",
    "usd": "USD",
}


def _resolve_book_currency_token(raw: str) -> str | None:
    t = raw.strip()
    if len(t) == 3 and t.isalpha():
        u = t.upper()
        if u in ("CNY", "USD"):
            return u
    return TEXT_BOOK_CURRENCY.get(t) or TEXT_BOOK_CURRENCY.get(t.lower(), None)


def _pop_book_currency(context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("book_currency", None)


async def _book_entry(update: Update, context: ContextTypes.DEFAULT_TYPE, currency: str) -> int:
    q = update.callback_query
    if not q:
        return ConversationHandler.END
    await q.answer()
    # 必须用 user_data：chat_data 在群内整群共享，会串用户
    context.user_data["book_currency"] = currency
    label = "人民币" if currency == "CNY" else "美金"
    text = (
        f"已选{label}。请输入金额与备注（备注可选）。\n"
        "金额为负表示扣除，例如：-100 退款 或 28.5 咖啡"
    )
    kb = book_amount_prompt_keyboard()
    try:
        await q.edit_message_text(text, reply_markup=kb)
    except BadRequest as e:
        logger.warning("book_entry edit: %s", e)
        await q.message.reply_text(text, reply_markup=kb, **REPLY_THREAD)
    return WAIT_AMOUNT


async def book_cny(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    return await _book_entry(update, context, "CNY")


async def book_usd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    return await _book_entry(update, context, "USD")


async def try_record_book(
    message,
    chat,
    *,
    input_currency: str,
    amount: float,
    note: str | None,
    error_reply_markup,
) -> bool:
    """拉汇率、写库并回复。成功返回 True；失败已 reply，返回 False。"""
    ic = input_currency
    if ic not in ("CNY", "USD"):
        ic = "CNY"
    try:
        rate = await get_chat_usd_cny_rate(
            DATABASE_PATH, chat.id, FIXED_USD_CNY_RATE
        )
        cny, usd = convert_amounts(ic, amount, rate)
    except ValueError as e:
        await message.reply_text(
            str(e) or "输入无效。",
            reply_markup=error_reply_markup,
            **REPLY_THREAD,
        )
        return False

    created_at = datetime.now(UTC)
    try:
        await insert_transaction(
            DATABASE_PATH,
            chat_id=chat.id,
            chat_type=chat.type,
            note=note,
            input_currency=ic,
            amount_input=amount,
            amount_cny=cny,
            amount_usd=usd,
            usd_cny_rate=rate,
            created_at=created_at,
        )
    except Exception:
        logger.exception("insert_transaction")
        await message.reply_text(
            "保存失败，请稍后再试。",
            reply_markup=error_reply_markup,
            **REPLY_THREAD,
        )
        return False

    msg = format_transaction_confirm(
        created_iso=created_at.isoformat(),
        amount_cny=cny,
        amount_usd=usd,
        usd_cny_rate=rate,
        note=note,
        tz_name=TZ,
    )
    await message.reply_text(msg, reply_markup=main_menu(), **REPLY_THREAD)
    return True


async def book_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return WAIT_AMOUNT
    text = update.message.text.strip()
    parts = text.split(None, 1)
    try:
        amount = float(parts[0].replace(",", ""))
    except (ValueError, IndexError):
        await update.message.reply_text(
            "无法解析金额，请重试，例如：28.5 午餐、-50 退款",
            reply_markup=book_amount_prompt_keyboard(),
            **REPLY_THREAD,
        )
        return WAIT_AMOUNT
    note = parts[1].strip() if len(parts) > 1 else None
    if note == "":
        note = None

    chat = update.effective_chat
    if not chat:
        return ConversationHandler.END

    ic = context.user_data.get("book_currency", "CNY")
    if ic not in ("CNY", "USD"):
        ic = "CNY"

    ok = await try_record_book(
        update.message,
        chat,
        input_currency=ic,
        amount=amount,
        note=note,
        error_reply_markup=book_amount_prompt_keyboard(),
    )
    if ok:
        _pop_book_currency(context)
        return ConversationHandler.END
    return WAIT_AMOUNT


async def conv_cancel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    q = update.callback_query
    if q:
        await q.answer()
    _pop_book_currency(context)
    if q:
        try:
            await q.edit_message_text("主菜单", reply_markup=main_menu())
        except BadRequest:
            await context.bot.send_message(
                chat_id=q.message.chat_id,
                text="主菜单",
                reply_markup=main_menu(),
                reply_parameters=ReplyParameters(message_id=q.message.message_id),
            )
    return ConversationHandler.END


async def conv_cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    _pop_book_currency(context)
    if update.message:
        await update.message.reply_text(
            "已取消记账。", reply_markup=main_menu(), **REPLY_THREAD
        )
    return ConversationHandler.END


async def conv_start_or_menu_during_book(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    """等待金额时发 /start 或 /menu，结束对话并展示主菜单。"""
    _pop_book_currency(context)
    await cmd_start(update, context)
    return ConversationHandler.END


async def book_interrupt(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """等待金额时若点击账单/统计/主菜单等，结束对话并执行对应菜单。"""
    q = update.callback_query
    if not q or not q.data:
        return ConversationHandler.END
    await q.answer()
    _pop_book_currency(context)
    await process_callback_query(q, context, q.data)
    return ConversationHandler.END


async def book_timeout(_update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """conversation_timeout 到期时清理本用户的待选币种。"""
    _pop_book_currency(context)


def _build_conv_handler() -> ConversationHandler:
    states: dict = {
        WAIT_AMOUNT: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, book_amount),
            CallbackQueryHandler(
                book_interrupt,
                pattern=r"^(menu:|stat:|bill:)",
            ),
        ],
        ConversationHandler.TIMEOUT: [TypeHandler(Update, book_timeout)],
    }
    kw: dict = dict(
        entry_points=[
            CallbackQueryHandler(book_cny, pattern="^book:c$"),
            CallbackQueryHandler(book_usd, pattern="^book:u$"),
        ],
        states=states,
        fallbacks=[
            CallbackQueryHandler(conv_cancel_callback, pattern="^menu:main$"),
            CommandHandler("cancel", conv_cancel_command),
            CommandHandler("start", conv_start_or_menu_during_book),
            CommandHandler("menu", conv_start_or_menu_during_book),
        ],
        per_user=True,
        per_chat=True,
        name="book",
        allow_reentry=True,
    )
    if BOOK_CONVERSATION_TIMEOUT is not None:
        kw["conversation_timeout"] = BOOK_CONVERSATION_TIMEOUT
    return ConversationHandler(**kw)


conv_handler = _build_conv_handler()


async def _clear_book_conversation(application: Application, update: Update) -> None:
    """结束按钮记账对话状态，避免与文本直记叠加（如仍在「等待金额」）。"""
    user = update.effective_user
    if user is not None:
        application.user_data[user.id].pop("book_currency", None)
    if update.effective_chat is None:
        return
    try:
        key = conv_handler._get_key(update)
    except RuntimeError:
        return
    async with conv_handler._timeout_jobs_lock:
        job = conv_handler.timeout_jobs.pop(key, None)
        if job is not None:
            job.schedule_removal()
    conv_handler._update_state(ConversationHandler.END, key)


async def cmd_text_direct_book(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """文本直记：记账 人民币 200、记账 美金 10 麦咖啡"""
    msg = update.message
    if not msg or not msg.text:
        return
    text = msg.text.strip()
    m = BOOK_TEXT_PATTERN.match(text)
    if not m:
        return
    cur_raw, rest = m.group(1).strip(), m.group(2).strip()
    ic = _resolve_book_currency_token(cur_raw)
    chat = update.effective_chat
    try:
        if not chat:
            return
        if not ic:
            await msg.reply_text(
                "币种请使用：人民币、美金 或 美元（也可写 CNY / USD）",
                reply_markup=main_menu(),
                **REPLY_THREAD,
            )
            return
        parts = rest.split(None, 1)
        try:
            amount = float(parts[0].replace(",", ""))
        except (ValueError, IndexError):
            await msg.reply_text(
                "格式示例：记账 人民币 200、记账 美金 10 麦咖啡、记账 人民币 -1000（负数表示扣除）",
                reply_markup=main_menu(),
                **REPLY_THREAD,
            )
            return
        note = parts[1].strip() if len(parts) > 1 else None
        if note == "":
            note = None

        await try_record_book(
            msg,
            chat,
            input_currency=ic,
            amount=amount,
            note=note,
            error_reply_markup=main_menu(),
        )
    finally:
        await _clear_book_conversation(context.application, update)
