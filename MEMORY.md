# MEMORY.md — OpenClaw Workspace

## Human
- **Имя:** Олег (@o_konovalov)
- **Язык:** русский
- **Часовой пояс:** Europe/Moscow
- **Обращение:** Олег (он)

## Setup (HP Machine)

| Компонент | Детали |
|-----------|--------|
| Клиент | MacBook |
| Сервер | HP/Windows, SSH с key auth |
| Оболочка | WSL/Ubuntu на HP |
| Terminal | tmux |

## Инструменты

| Инструмент | Где | Заметки |
|------------|-----|---------|
| Aider | WSL на HP | Запускать из workspace или git repo |
| Telegram | MacBook | Работает; канал прямого чата активен |
| Wormsoft API | — | `OPENAI_BASE_URL=https://ai.wormsoft.ru/api/gpt` |
| Модель | wormsoft/code/medium | Предпочитать для кода |

## Правила

- **Секреты** → в `secrets.env`, НЕ в память
- Предпочитать короткие, прямые инструкции
- Шаг за шагом, без лишней болтовни
