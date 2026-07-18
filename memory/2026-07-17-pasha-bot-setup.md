# 2026-07-17 19:07 — Pasha Bot: установка на VPS

## Контекст
Олег попросил сделать отдельного Telegram-бота для сына Павла (10 лет),
чтобы я (Matilda) могла с ним общаться, учить, поддерживать. Ценности —
либеральные, главная — человеческая жизнь.

## Что сделано
1. Создан бот у BotFather: `@PashaKonovalov_Bot`, токен получен.
2. Токен сохранён в `/home/openclaw/.openclaw/state/pasha-bot-token.txt` (chmod 600).
3. Создана изолированная папка `/home/openclaw/pasha-bot/` с `data/`, `logs/`, `venv/`, `bot.py`.
4. Создан venv, установлен `requests`.
5. Написан `bot.py` (237 строк):
   - Polling через Telegram API
   - Per-user history в SQLite
   - Детский тон, либеральные ценности, явные границы (без медицины/юристов)
   - Детектор тревожных сигналов → уведомление Олегу
   - Команда `/parent` — показ последних сообщений ребёнка
   - `/start`, `/help`, `/clear`
6. Создан systemd unit `pasha-bot.service` (User=openclaw, своя зона).
7. `systemctl daemon-reload` выполнен. **Старт НЕ делал.**
8. Создан `memory/pasha-bot.md` — карточка проекта.

## Изоляция проверена
- `lesnaya-worker-bot` — отдельный процесс, своя папка, не затронут.
- `lesnaya-api` (port 8010) — отдельный процесс, не затронут.
- `openclaw-debtbot` — отдельный процесс (`/opt/debtmail/` + `/home/openclaw/.openclaw/workspace/debt_bot/`), не затронут.
- `pasha-bot` создан в `/home/openclaw/pasha-bot/` — никаких пересечений.

## Pending
- LLM для бота: на VPS своей модели нет. Сейчас бот отвечает заглушкой.
  Нужно решение: Ollama локально / платный API / прокси через Matilda-HP.
- Запуск бота отложен до решения про LLM.
- Тест первого диалога — после запуска.

## Урок
Если что-то настраиваешь впервые через SSH heredoc/scp — `write` локально + scp надёжнее.
scp /dev/stdin НЕ работает в моей среде.
