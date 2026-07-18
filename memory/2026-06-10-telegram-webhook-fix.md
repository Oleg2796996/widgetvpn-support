# 2026-06-10 — Telegram Webhook Final Fix

## КОРНЕВАЯ ПРИЧИНА (нашёл Олег в 08:20)
- VPS `5.129.193.54` — **JSC "TIMEWEB", Moscow, Russia (AS9123)**
- Telegram-узлы — **Hetzner Frankfurt** (IP `178.63.67.106`)
- **DPI/фильтр** на магистральных каналах блокирует входящие HTTPS от зарубежных IP к российским хостингам (Telegram распознаётся по SNI/ALPN/флоу)
- Telegram API (исходящие) работает, потому что это к зарубежным IP (Hetzner)
- Webhook (входящие) — не работает, потому что в РФ
- **Curl из РФ к 5.129.193.54:443 работает** (внутри РФ → внутри РФ, DPI пропускает)
- **Curl из Hetzner к 5.129.193.54:443 — таймаут** (DPI блокирует)

## РЕШЕНИЕ (применили в 08:22)
**Tailscale Funnel** — HTTPS endpoint от Tailscale DERP (Frankfurt) напрямую к HP, минуя РФ:

```
https://desktop-l3gkj27.tail7ed80f.ts.net/webhook
  ↓ Tailscale Funnel (Frankfurt)
http://127.0.0.1:8000/webhook/telegram
  ↓ FastAPI collector
```

Команды:
```bash
tailscale funnel --bg --set-path=/webhook http://127.0.0.1:8000/webhook/telegram
curl "https://api.telegram.org/bot${TOKEN}/setWebhook" \
  -d "url=https://desktop-l3gkj27.tail7ed80f.ts.net/webhook" \
  -d "allowed_updates=[\"message\"]" \
  -d "drop_pending_updates=true"
```

## Результат (подтверждено в 08:25 МСК)
- Олег нажал `/start` в `@SensifyBot_bot` → бот мгновенно ответил приветствием + список команд
- Полный цикл: Telegram (Hetzner) → Tailscale Funnel (Frankfurt) → HP:8000 → бот → Олег
- **DPI/магистральный фильтр RU-хостингов к зарубежным сервисам** — известный паттерн, Tailscale Funnel его полностью обходит

## Архитектура (финальная)
| Сервис | URL | Маршрут | Для кого |
|--------|-----|---------|----------|
| Дашборд | https://sensify.duckdns.org/ | VPS nginx (RU) → Tailscale → HP | Юзеры из РФ |
| API | https://sensify.duckdns.org/api/* | VPS nginx → HP | Юзеры из РФ |
| Webhook TG | https://desktop-l3gkj27.tail7ed80f.ts.net/webhook | Tailscale Funnel (FR) → HP:8000 | Telegram (Hetzner) |
| UDP/ESP32 | 192.168.1.80:5005 | Локалка | ESP32 в WiFi |

## Что сделано 10.06.2026 (пока ESP32 в пути)
1. ✅ **Симулятор суточного цикла** `simulator/daily_sim.py` — 24ч с реалистичными паттернами (сон/пробуждение/работа/отдых/падения). 3 сценария: home/office/elderly. Ускорение 60-4000x. Тест: 5 пакетов за 1.2с, elderly-профиль работает.
2. ✅ **Polling fallback** в `telegram_bot.py` — если webhook битый (Telegram выдает `last_error: Connection timed out`), `maybe_enable_polling()` при старте коллектора или по cron включает long-polling. Протестировано: снёс webhook → polling-таск подхватил → бот ответил на `/start`. 
3. ✅ **Коллектор перезапущен** с новым кодом: PID 171742, http://0.0.0.0:8000.
4. ✅ **Webhook на Funnel URL** (не на duckdns): `https://desktop-l3gkj27.tail7ed80f.ts.net/webhook`.

## Команды для теста (пока плата едет)
- Симулятор суток: `cd ~/room-monitor && .venv/bin/python simulator/daily_sim.py --scenario home --interval 0.3 --speed 1200`
- Симулятор с падением: `... --scenario elderly --fall-rate 2`
- Проверить polling-фоллбэк: `curl -X POST https://api.telegram.org/bot${TOKEN}/setWebhook -d url=https://webhook.site/test` → перезапустить коллектор → в логе `TG polling started`

## Что осталось из плана (по приоритету)
- ⏳ MQTT-подписчик в collector/main.py — слушать топики от RuView (для реальной платы)
- ⏳ WebSocket/SSE в дашборд для real-time
- ⏳ Команды `/rooms` и `/graph` в боте
- ⏳ Multi-room в БД (room_id сейчас хардкод "room_1")
