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

## Правила

- **Секреты** → в `secrets.env`, НЕ в память
- Предпочитать короткие, прямые инструкции
