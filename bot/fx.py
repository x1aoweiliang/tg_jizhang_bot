from __future__ import annotations

from typing import Literal

InputCurrency = Literal["CNY", "USD"]


def convert_amounts(
    input_currency: InputCurrency,
    amount: float,
    usd_cny_rate: float,
) -> tuple[float, float]:
    """(amount_cny, amount_usd)。金额为负表示扣除，与正数使用同一套换算公式。"""
    if amount == 0:
        raise ValueError("金额不能为 0")
    if usd_cny_rate <= 0:
        raise ValueError("汇率数据无效")
    if input_currency == "CNY":
        return amount, amount / usd_cny_rate
    return amount * usd_cny_rate, amount
