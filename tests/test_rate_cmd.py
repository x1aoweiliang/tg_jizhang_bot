from bot.handlers.rate_cmd import SET_RATE_PATTERN


def test_set_rate_pattern():
    m = SET_RATE_PATTERN.match("设置汇率 6.95")
    assert m and float(m.group(1)) == 6.95
    m2 = SET_RATE_PATTERN.match("设置汇率  6.95")
    assert m2 and float(m2.group(1)) == 6.95
