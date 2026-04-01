"""PTB v22+：私聊里 `Message.reply_text` 在 `do_quote=None` 时不会设置 reply_parameters，客户端不显示「回复」引用条。"""

REPLY_THREAD = {"do_quote": True}
