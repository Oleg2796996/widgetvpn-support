# MEMORY.md — OpenClaw Workspace

## Setup (HP Machine)

| Компонент | Детали |
|-----------|--------|
| Сервер | HP/Windows, WSL/Ubuntu |
| SSH | key auth с MacBook, не пароль |
| Terminal | tmux на HP |
| Aider | Запускать из workspace или git repo |

## Инструменты

| Инструмент | Где | Заметки |
|------------|-----|---------|
| Aider | WSL на HP | |
| Telegram | MacBook | Канал прямого чата активен |
| Wormsoft API | — | `OPENAI_BASE_URL=https://ai.wormsoft.ru/api/gpt` |
| Модель | wormsoft/code/medium | Предпочитать для кода |

## Браузерная автоматизация ✅

OpenClaw умеет работать с сайтами через браузер:
- **Playwright** — основной инструмент для автоматизации
- **Browser use** — AI-ориентированный интерфейс для браузерных задач
- Использовать когда нужно: парсинг страниц, заполнение форм, навигация по сайтам

## Chat stats dashboard
- Current good state: `https://desktop-l3gkj27.tail7ed80f.ts.net/` serves the stats dashboard.
- The dashboard auto-refreshes every 15 seconds and on tab focus.
- The manual refresh button calls `/refresh` to regenerate `event_ledger.jsonl` and `stats.json` before reloading the page.
- If the dashboard regresses, restore this implementation first.

**Установка (WSL/HP):**

