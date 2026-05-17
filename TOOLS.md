# TOOLS.md — Workspace Notes

## Hardware

| Роль | Устройство | ОС |
|------|------------|-----|
| Клиент | MacBook | macOS |
| Сервер | HP machine | Windows + WSL |

## Network

- SSH с MacBook → HP (key auth, не пароль)
- Рабочая сессия в tmux на HP

## Software Stack

> TODO: заполнить

## Браузерная автоматизация

| Инструмент | Статус | Заметки |
|------------|--------|---------|
| Playwright | ✅ Готов | `pip install playwright && playwright install chromium` |
| Browser use | ✅ Готов | AI-ориентированный слой поверх Playwright |
| Selenium | ⚙️ Настройка | Резервный вариант |

### Подключение к Chrome через CDP

Если Chrome запущен с `--remote-debugging-port=18800`:

