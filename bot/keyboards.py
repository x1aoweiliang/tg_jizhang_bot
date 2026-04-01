from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def _main_buttons_row() -> list[InlineKeyboardButton]:
    return [
        InlineKeyboardButton("账单", callback_data="menu:bill"),
        InlineKeyboardButton("统计", callback_data="menu:stat"),
        InlineKeyboardButton("记账", callback_data="menu:book"),
    ]


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([_main_buttons_row()])


def with_main_menu(markup: InlineKeyboardMarkup) -> InlineKeyboardMarkup:
    """在现有键盘下方追加主菜单一行（账单 / 统计 / 记账）。"""
    rows = [list(row) for row in markup.inline_keyboard]
    rows.append(_main_buttons_row())
    return InlineKeyboardMarkup(rows)


def book_amount_prompt_keyboard() -> InlineKeyboardMarkup:
    """等待输入金额时：可返回选币种，或直接进入账单/统计/记账。"""
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("返回选币种", callback_data="menu:book")],
            _main_buttons_row(),
        ]
    )


def bill_period_menu() -> InlineKeyboardMarkup:
    base = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("今天", callback_data="bill:t:0"),
                InlineKeyboardButton("昨天", callback_data="bill:y:0"),
            ],
            [
                InlineKeyboardButton("近三天", callback_data="bill:3:0"),
                InlineKeyboardButton("近七天", callback_data="bill:7:0"),
            ],
            [
                InlineKeyboardButton("本月", callback_data="bill:m:0"),
                InlineKeyboardButton("近一月", callback_data="bill:30:0"),
            ],
            [InlineKeyboardButton("返回", callback_data="menu:main")],
        ]
    )
    return with_main_menu(base)


def stat_period_menu() -> InlineKeyboardMarkup:
    base = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("今天", callback_data="stat:t"),
                InlineKeyboardButton("昨天", callback_data="stat:y"),
            ],
            [
                InlineKeyboardButton("近三天", callback_data="stat:3"),
                InlineKeyboardButton("近七天", callback_data="stat:7"),
            ],
            [
                InlineKeyboardButton("本月", callback_data="stat:m"),
                InlineKeyboardButton("近一月", callback_data="stat:30"),
            ],
            [InlineKeyboardButton("返回", callback_data="menu:main")],
        ]
    )
    return with_main_menu(base)


def book_currency_menu() -> InlineKeyboardMarkup:
    base = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("人民币", callback_data="book:c"),
                InlineKeyboardButton("美金", callback_data="book:u"),
            ],
            [InlineKeyboardButton("返回", callback_data="menu:main")],
        ]
    )
    return with_main_menu(base)


def bill_pagination_keyboard(period: str, page: int, has_prev: bool, has_next: bool) -> InlineKeyboardMarkup:
    row = []
    if has_prev:
        row.append(
            InlineKeyboardButton("上一页", callback_data=f"bill:{period}:{page - 1}")
        )
    if has_next:
        row.append(
            InlineKeyboardButton("下一页", callback_data=f"bill:{period}:{page + 1}")
        )
    rows = [row] if row else []
    rows.append([InlineKeyboardButton("返回", callback_data="menu:bill")])
    return with_main_menu(InlineKeyboardMarkup(rows))
