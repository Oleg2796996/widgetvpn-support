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

### Chrome на HP

Chrome запускается с флагом: `--remote-debugging-port=18800`

### Подключение к Chrome через CDP

После запуска Chrome с `--remote-debugging-port=18800`, подключение через Playwright/CDP:

**⚠️ Важно:** `curl http://127.0.0.1:18800/json/version` отвечает, но browser attach пока нестабилен. Нужна рабочая CDP/Playwright-интеграция для avito.ru.
