from bot.handlers.book import (
    BOOK_TEXT_PATTERN,
    TEXT_BOOK_CURRENCY,
    _resolve_book_currency_token,
)
from bot.handlers.menu import TEXT_BILL_STAT_PATTERN, TEXT_PERIOD_TO_CODE


def test_book_text_regex_and_currency():
    m = BOOK_TEXT_PATTERN.match("记账 人民币 200")
    assert m and m.group(1) == "人民币" and m.group(2) == "200"
    m2 = BOOK_TEXT_PATTERN.match("记账 美金 10 麦咖啡")
    assert m2 and m2.group(2) == "10 麦咖啡"
    m3 = BOOK_TEXT_PATTERN.match("记账 人民币 -1000")
    assert m3 and m3.group(2) == "-1000"
    assert _resolve_book_currency_token("人民币") == "CNY"
    assert _resolve_book_currency_token("usd") == "USD"
    assert TEXT_BOOK_CURRENCY["美元"] == "USD"


def test_bill_stat_regex():
    m = TEXT_BILL_STAT_PATTERN.match("账单 今天")
    assert m and m.group(1) == "账单" and m.group(2) == "今天"
    m2 = TEXT_BILL_STAT_PATTERN.match("统计本月")
    assert m2 and m2.group(1) == "统计" and m2.group(2) == "本月"


def test_period_aliases():
    assert TEXT_PERIOD_TO_CODE["近三天"] == "3"
    assert TEXT_PERIOD_TO_CODE["近30天"] == "30"
