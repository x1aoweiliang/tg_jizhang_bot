import pytest

from bot.fx import convert_amounts


def test_convert_cny_to_dual():
    rate = 7.2
    cny, usd = convert_amounts("CNY", 72.0, rate)
    assert cny == 72.0
    assert abs(usd - 10.0) < 1e-9


def test_convert_usd_to_dual():
    rate = 7.2
    cny, usd = convert_amounts("USD", 10.0, rate)
    assert usd == 10.0
    assert abs(cny - 72.0) < 1e-9


def test_convert_negative_cny_deduction():
    rate = 7.2
    cny, usd = convert_amounts("CNY", -72.0, rate)
    assert cny == -72.0
    assert abs(usd - (-10.0)) < 1e-9


def test_convert_negative_usd_deduction():
    rate = 7.2
    cny, usd = convert_amounts("USD", -10.0, rate)
    assert usd == -10.0
    assert abs(cny - (-72.0)) < 1e-9


def test_convert_rejects_zero_amount():
    with pytest.raises(ValueError, match="0"):
        convert_amounts("CNY", 0, 7.2)
