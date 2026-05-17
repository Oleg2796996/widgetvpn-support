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

| Компонент | Команда установки |
|-----------|-------------------|
| Playwright | `pip install playwright && playwright install chromium` |
| Browser use | `pip install browser-use` |

## Браузерная автоматизация

### Запуск Chrome с отладкой

На HP (WSL или Windows):

