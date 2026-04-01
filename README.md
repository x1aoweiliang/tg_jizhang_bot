# Telegram 记账机器人

## 运行

```bash
cd tg_jizhang_bot
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 填入 BOT_TOKEN
python -m bot.main
```

环境变量：`BOT_TOKEN`（必填）、`TZ`、`DATABASE_PATH`、默认汇率 **`USD_CNY_RATE`（默认 6.9）**。每个私聊/群在数据库中有独立汇率记录，首次记账或查看「当前汇率」时写入默认值；发「设置汇率 x.xx」可修改本对话汇率，仅影响之后新记账。

## 测试

```bash
pytest tests/ -q
```

## 手动验收建议

1. **私聊**：`/start` 出现主菜单；记账（人民币/美金）→ 输入 `10 测试` → 收到含时间、人民币、美金、汇率的确认；账单「今天」可见该条；统计「今天」条数与合计正确。
2. **群组**：将机器人拉入群，在群内同样走一遍菜单与记账，确认与私聊数据分离、群内多条消息共用同一账本。
3. **中断**：进入「请输入金额」后点击「账单」或「统计」子菜单，应退出记账流程并正常打开对应界面。
4. **分页**：账单超过 10 条时「上一页 / 下一页」可用。
