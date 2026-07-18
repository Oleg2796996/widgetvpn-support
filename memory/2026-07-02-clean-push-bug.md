# Bug: "Result" push after cleaning завершения не приходит

## Симптом
Олег нажимает «✅ Закончить» → приходит «Принято! Уборка зафиксирована» (норм).
Через ~2 сек **не приходит** push с «📊 Результат проверки».

## Корень (по логам /opt/lesnaya-skazka-bot/logs/bot.err.log)
```
2026-07-02 16:33:33,855 [ERROR] worker_bot: send verify result to worker 2 failed: 
    Telegram server says - Bad Request: can't parse entities: 
    Can't find end of the entity starting at byte offset 185

2026-07-02 16:33:33,868 [ERROR] worker_bot: notify_owner failed: 
    Telegram server says - Bad Request: can't parse entities: 
    Can't find end of the entity starting at byte offset 124
```

## Причина
Telegram парсит f-строки как **MarkdownV2**. В тексте есть **непарные `*`** или
`\\n` интерпретируется не как перенос строки, а как 2 лит. символа.
Из-за escape-обработки при вставке блоков в f-строки `\\n` превратился
в двойной backslash + n литералы — Markdown не находит end of entity.

Текст-шаблон (worker_bot.py:600-605):
```python
result_text = (
    f"📊 *Результат проверки уборки «{house_name}»*\n\n"
    f"✅ Верифицировано: *{completed.verified_min} / {completed.claimed_min} мин* ({ratio_pct}%)\n"
    f"💰 К оплате: *{completed.payout_rub:.0f}₽*{flags_text}"
)
```

Проблема — в строке с `*…*` есть ` *` (звёздочка перед ₽) и одновременно открытый
`*{…}*` выше. Если `flags_text` пустой → лишняя `*` остаётся без пары.

## Фикс (2 варианта)

### Вариант 1 — убрать Markdown (самый безопасный)
`await bot.send_message(worker_tg_id, result_text, parse_mode=None)`

### Вариант 2 — убрать лишнюю `*`
```python
f"💰 К оплате: *{completed.payout_rub:.0f}₽*{flags_text}"
↓
f"💰 К оплате: *{completed.payout_rub:.0f}₽*{flags_text}".replace("**", "*")
```
или (чище):
```python
f"💰 К оплате: {completed.payout_rub:.0f}₽{flags_text}"
```

## Как применить (после того как VPS 159.255.37.40 поднимется)
```bash
ssh -i /home/oleg/.ssh/id_matilda_vps_eu root@159.255.37.40
# В файле /opt/lesnaya-skazka-bot/collector/worker_bot.py:
# 1) result_text: убрать * вокруг ₽ или parse_mode=None
# 2) notify_owner text: убрать * или parse_mode=None
# 3) systemctl restart lesnaya-bot
# 4) хард-верифицировать — сделать /checkin → /checkout → /clean → начать → закончить
```

## Текущий статус
- VPS `159.255.37.40` **DOWN** (100% packet loss).
- Соединение по основному IP пропало примерно в 19:50-20:00 MSK.
- Tailscale `100.108.89.110 sensify-vps` — другой хост, наш проект НЕ там.
- Бот `@WorkerControlSAI_bot` и dashboard `https://desktop-l3gkj27.tail7ed80f.ts.net/skazka/`
  зависят от этого VPS.
- Нужен Олег для проверки VPS через панель хостера (Hetzner/Timeweb).
