> # ⚠️ SUPERSEDED — НЕ ИСПОЛЬЗОВАТЬ КАК ИСТОЧНИК ПРАВДЫ ⚠️
>
> Этот файл заменён новой структурой `/pilot-docs/00-11`.
> См. **[`_archive/README.md`](./README.md)** для маппинга legacy → новые доки.
>
> Возможно, тут есть **ошибки и устаревшая информация**. Всегда проверяй в актуальных доках.
>
> ---

# 09 — Переустановка VPS (12.07.2026) и текущая топология

> **Критичный документ.** Заменяет устаревший `08-vps-access-architecture.md` (от 06.07.2026).
> Описывает ТЕКУЩЕЕ состояние VPS после полной переустановки 12 июля 2026.

## TL;DR

| Что | Значение |
|---|---|
| **Публичный IP** | `2.27.1.2` |
| **SSH-порт** | `2091` (нестандартный, защита от скана) |
| **SSH-пользователь** | `openclaw` (sudo через пароль) |
| **SSH-ключ** | `~/.ssh/id_ed25519_vps` (ed25519, без passphrase) |
| **Tailscale IP** | `100.108.89.110` |
| **Дата переустановки** | 2026-07-12 (новая VM, чистая установка Ubuntu 24.04) |
| **Предыдущая VM** | Удалена Олегом (load average 594, cortexmesh-dashboard.service watchdog loop) |

## Что развёрнуто на VPS

### Сервисы (systemd, active)

| Service | Порт | Команда | Логи |
|---|---|---|---|
| `lesnaya-api.service` | `0.0.0.0:8010` | `uvicorn collector.skazka_api:app` | `/home/openclaw/lesnaya-skazka-bot/logs/skazka_api.log` |
| `lesnaya-worker-bot.service` | — | `python -m collector.worker_bot` | `/home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log` |

### Процессы (типичные)

```
openclaw  711  /home/openclaw/.openclaw/state/venv-debtbot/bin/python /home/openclaw/.openclaw/workspace/debt_bot/bot.py  # debtbot — НЕ ТРОГАТЬ
openclaw  71535 /home/openclaw/lesnaya-skazka-bot/venv/bin/python -m uvicorn collector.skazka_api:app --host 0.0.0.0 --port 8010
openclaw  71536 /home/openclaw/lesnaya-skazka-bot/venv/bin/python -m collector.worker_bot
sshd       —   порт 2091
```

**⚠️ debtbot** (`/home/openclaw/.openclaw/state/venv-debtbot/`) — отдельный сервис Олега, **НЕ ТРОГАТЬ**, он не наш.

### Файлы

```
/home/openclaw/
├── lesnaya-skazka-bot/                              # НАШ проект
│   ├── collector/
│   │   ├── worker_bot.py         # aiogram polling Telegram
│   │   ├── skazka_api.py         # FastAPI dashboard API
│   │   ├── cleaning_service.py   # логика уборок
│   │   ├── cleaning_models.py    # SQLAlchemy models
│   │   ├── database.py           # DB connection + Event model (reconstructed)
│   │   ├── sensor_verifier.py    # проверка датчиков
│   │   ├── config.py             # BRAND_NAME, PUBLIC_URL (reconstructed)
│   │   └── activity_engine.py    # ActivityEngine
│   ├── data/
│   │   ├── sensify.db            # БД 143 KB (чистая, 12.07.2026 ~22:25)
│   │   └── sensify.db.before-full-clean-20260712-1926   # pre-cleanup snapshot
│   ├── logs/                     # service stdout/stderr
│   ├── secrets/telegram-bot.env  # TELEGRAM_BOT_TOKEN=***
│   ├── venv/                     # python venv
│   ├── .env                      # env для systemd
│   └── LESNAYA-SKAZKA-ARCH.md    # архитектура (sync с workspace)
└── .openclaw/state/venv-debtbot/ # DEBTBOT — НЕ ТРОГАТЬ
```

## Как восстановить VPS с нуля (если опять что-то сломается)

### Что подготовить на HP

```bash
# 1. SSH-ключ
test -f ~/.ssh/id_ed25519_vps || ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_vps -N ""

# 2. Исходники (HP dev-copy)
ls /home/oleg/lesnaya-skazka-bot/collector/ | head -10
# Должны быть: worker_bot.py, skazka_api.py, cleaning_service.py, cleaning_models.py

# 3. Telegram bot token
cat ~/.openclaw/workspace/secrets/telegram-bot.env
# Одна строка: TELEGRAM_BOT_TOKEN=***
```

### На новой VM (root пароль есть в `/home/oleg/.openclaw/workspace/secrets/vps-access.env`)

```bash
# 1. Создать пользователя и перенести SSH на 2091
useradd -m -s /bin/bash openclaw
mkdir -p /home/openclaw/.ssh
echo 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI... openclaw-from-hp' > /home/openclaw/.ssh/authorized_keys
chown -R openclaw:openclaw /home/openclaw/.ssh
chmod 700 /home/openclaw/.ssh && chmod 600 /home/openclaw/.ssh/authorized_keys

# Меняем порт (Ubuntu 24.04 socket activation issue на порте 22!)
cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak
sed -i 's/^#Port 22/Port 2091/' /etc/ssh/sshd_config
sed -i 's/^Port 22/Port 2091/' /etc/ssh/sshd_config
# Добавить PasswordAuthentication yes (временно для первого входа)
sed -i 's/^PasswordAuthentication no/PasswordAuthentication yes/' /etc/ssh/sshd_config
systemctl restart ssh
# Проверить с другой консоли: ssh -p 2091 openclaw@2.27.1.2

# 2. UFW firewall
apt install -y ufw
ufw allow 2091/tcp
ufw allow 80/tcp
ufw allow 443/tcp
# Сразу заблокировать 22 от всего мира (провайдер блокирует сам, но на всякий)
ufw deny 22/tcp
ufw --force enable

# 3. Базовые пакеты
apt update && apt install -y python3-pip python3-venv python3-dev build-essential libffi-dev libssl-dev sqlite3 curl rsync ufw fail2ban unattended-upgrades

# 4. Tailscale
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up --ssh
# Авторизовать: https://login.tailscale.com/admin/machines

# 5. Скопировать код с HP
rsync -azP -e "ssh -i /home/oleg/.ssh/id_ed25519_vps -p 2091" \
  /home/oleg/lesnaya-skazka-bot/ \
  openclaw@100.108.89.110:/home/openclaw/lesnaya-skazka-bot/ \
  --exclude='venv' --exclude='__pycache__' --exclude='logs/*' \
  --exclude='data/sensify.db' --exclude='data/*.bak'

# 6. venv и зависимости
cd /home/openclaw/lesnaya-skazka-bot
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install aiogram fastapi 'uvicorn[standard]' httpx sqlalchemy aiosqlite pydantic 'pydantic-settings>=2' python-dateutil

# 7. Скопировать database.py и config.py (БЫЛИ УТЕРЯНЫ при reinstall!)
# На HP: /home/oleg/lesnaya-skazka-bot/collector/database.py и config.py
rsync -azP -e "ssh -i /home/oleg/.ssh/id_ed25519_vps -p 2091" \
  /home/oleg/lesnaya-skazka-bot/collector/database.py \
  /home/oleg/lesnaya-skazka-bot/collector/config.py \
  openclaw@100.108.89.110:/home/openclaw/lesnaya-skazka-bot/collector/

# 8. Telegram bot token
mkdir -p /home/openclaw/lesnaya-skazka-bot/secrets
echo "TELEGRAM_BOT_TOKEN=***" > /home/openclaw/lesnaya-skazka-bot/secrets/telegram-bot.env
chmod 600 /home/openclaw/lesnaya-skazka-bot/secrets/telegram-bot.env

# 9. .env
cat > /home/openclaw/lesnaya-skazka-bot/.env << 'EOF'
TELEGRAM_BOT_TOKEN_FILE=/home/openclaw/lesnaya-skazka-bot/secrets/telegram-bot.env
LESNAYA_HP_API_URL=https://desktop-l3gkj27.tail7ed80f.ts.net
LESNAYA_EVENTS_DB_PATH=/home/openclaw/lesnaya-skazka-bot/data/sensify.db
LESNAYA_HP_API_TIMEOUT=5
EOF

# 10. Инициализировать БД
cd /home/openclaw/lesnaya-skazka-bot/collector
PYTHONPATH=/home/openclaw/lesnaya-skazka-bot ./venv/bin/python -c "from collector.database import init_db; init_db(); print('DB OK')"

# 11. Создать systemd-юниты (см. ниже)
```

### Systemd unit'ы

**`/etc/systemd/system/lesnaya-api.service`**:
```ini
[Unit]
Description=Lesnaya Skazka Admin API
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=openclaw
Group=openclaw
WorkingDirectory=/home/openclaw/lesnaya-skazka-bot/collector
Environment="PYTHONPATH=/home/openclaw/lesnaya-skazka-bot"
EnvironmentFile=/home/openclaw/lesnaya-skazka-bot/.env
ExecStart=/home/openclaw/lesnaya-skazka-bot/venv/bin/python -m uvicorn collector.skazka_api:app --host 0.0.0.0 --port 8010
Restart=always
RestartSec=10
StandardOutput=append:/home/openclaw/lesnaya-skazka-bot/logs/skazka_api.log
StandardError=append:/home/openclaw/lesnaya-skazka-bot/logs/skazka_api.log

[Install]
WantedBy=multi-user.target
```

**`/etc/systemd/system/lesnaya-worker-bot.service`**:
```ini
[Unit]
Description=Lesnaya Skazka Worker Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=openclaw
Group=openclaw
WorkingDirectory=/home/openclaw/lesnaya-skazka-bot/collector
Environment="PYTHONPATH=/home/openclaw/lesnaya-skazka-bot"
EnvironmentFile=/home/openclaw/lesnaya-skazka-bot/.env
ExecStart=/home/openclaw/lesnaya-skazka-bot/venv/bin/python -m collector.worker_bot
Restart=always
RestartSec=10
StandardOutput=append:/home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log
StandardError=append:/home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable lesnaya-api lesnaya-worker-bot
systemctl start lesnaya-api lesnaya-worker-bot
systemctl status lesnaya-api lesnaya-worker-bot
```

### Подключение к HP (после восстановления VPS)

```bash
# На HP — SSH-туннель + cron watchdog
cat > /home/oleg/skazka-api-tunnel.sh << 'EOF'
#!/bin/bash
set -euo pipefail
HOST="openclaw@100.108.89.110"
KEY="/home/oleg/.ssh/id_ed25519_vps"
PORT="2091"
REMOTE="127.0.0.1:8010"
LOCAL="127.0.0.1:8010"
LOG="/tmp/skazka-tunnel.log"
while true; do
    ssh -i "$KEY" -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ExitOnForwardFailure=yes -L "$LOCAL:$REMOTE" -N -p "$PORT" "$HOST" >> "$LOG" 2>&1 || true
    sleep 5
done
EOF
chmod +x /home/oleg/skazka-api-tunnel.sh
nohup /home/oleg/skazka-api-tunnel.sh > /dev/null 2>&1 &

# Cron watchdog: проверяет каждые 2 мин, что 127.0.0.1:8010 LISTEN
* * * * * /bin/bash -c '[ "$(ss -tln state listening sport = :8010 2>/dev/null | tail -1 | awk "{print \$1}")" = "LISTEN" ] || /home/oleg/skazka-api-tunnel.sh'
```

## ⚠️ Lessons (12.07.2026)

1. **`database.py` и `config.py` теряются при reinstall** — восстанавливать из HP-исходников или реконструировать. Хранить в `_archive/` или в git!
2. **`worker_bot.py` SECRETS_FILE** — путь к `/home/oleg/.openclaw/workspace/secrets/telegram-bot.env` (HP). На VPS надо патчить на `/home/openclaw/lesnaya-skazka-bot/secrets/telegram-bot.env` (сделано в восстановлении 12.07).
3. **`__pycache__` кэширует .py** — после изменений `database.py` обязательно `find . -name __pycache__ -exec rm -rf {} +` или `find . -name '*.pyc' -delete`.
4. **Ubuntu 24.04 + sshd port 22** — `ssh.socket` systemd activation мешает настройке. Перенести на 2091 **до** `systemctl restart ssh`.
5. **VPS мониторинг** — старая VM словила `cortexmesh-dashboard.service` watchdog loop → load 594, sshd MaxStartups exceeded. На новой VM этого сервиса нет (он относился к другому проекту Олега).
6. **debtbot** (`/home/openclaw/.openclaw/state/venv-debtbot/`) — другой проект Олега, **НЕ ТРОГАТЬ**.

## 🚨 Что НЕ делать на VPS

- ❌ НЕ запускать третий процесс polling'а Telegram-токен (`WorkerControlSAI_bot` id=8852607463) — будет 409 Conflict
- ❌ НЕ редактировать `/home/openclaw/.openclaw/state/venv-debtbot/` (debtbot)
- ❌ НЕ менять `ufw allow` без необходимости
- ❌ НЕ удалять `sensify.db` без `cp ... .bak`
- ❌ НЕ использовать `systemctl restart ssh` без проверки port=2091
- ❌ НЕ менять `Hostname=` или `/etc/hosts` (Tailscale авторизован по hostname)

## Что проверять если что-то сломалось

| Симптом | Что делать |
|---|---|
| `Connection refused` SSH | VNC/UI console → `systemctl status sshd`, `ufw status`, `tail /var/log/auth.log` |
| `401/409` от Telegram | `ss -tnp \| grep 149.154` — сколько polling, не больше 1 |
| БД не создалась | `PYTHONPATH=/home/openclaw/lesnaya-skazka-bot ./venv/bin/python -c "from collector.database import init_db; init_db()"` |
| `ModuleNotFoundError` | `find /home/openclaw/lesnaya-skazka-bot -name __pycache__ -exec rm -rf {} +` + `systemctl restart lesnaya-*` |
| `/skazka/api/*` не отвечает | `curl http://127.0.0.1:8010/api/today` — если 200, то туннель упал; иначе VPS-сервис |

## История

| Дата | Что |
|---|---|
| 2026-07-12 12:30 | Олег сообщил load avg 594 на VPS — cortexmesh-dashboard.service watchdog loop |
| 2026-07-12 18:00 | Олег переустановил VPS (новая VM, root login `xT8tF6iT5pbN`) |
| 2026-07-12 18:05 | Подключились по SSH root → создали openclaw, перенесли SSH на 2091 |
| 2026-07-12 18:10 | UFW + Tailscale + базовые пакеты (python3-pip, venv, sqlite3, fail2ban) |
| 2026-07-12 18:15 | Скопировали код через rsync с HP (100.92.49.28 → 100.108.89.110) |
| 2026-07-12 18:30 | Установлен venv + зависимости (aiogram, fastapi, sqlalchemy, aiohttp...) |
| 2026-07-12 18:35 | Реконструировали database.py (с Event моделью) и config.py |
| 2026-07-12 18:38 | Инициализирована БД sensify.db (143 KB) |
| 2026-07-12 18:40 | Скопирован telegram-bot.env, патчнут SECRETS_FILE путь в worker_bot.py |
| 2026-07-12 18:41 | Запущены lesnaya-api + lesnaya-worker-bot (active) |
| 2026-07-12 18:50 | Туннель HP:8010 → VPS:8010 поднят, cron watchdog |
| 2026-07-12 19:10 | Перезапуск worker_bot — почистили __pycache__, бот стартует чисто |
| 2026-07-12 19:25 | Tailscale Funnel /skazka → HP :8000/skazka — end-to-end OK |
| 2026-07-12 19:26 | Чистка houses + workers (полная БД, snapshot sensify.db.before-full-clean-20260712-1926) |
| 2026-07-12 19:30 | Рестарт lesnaya-api с UI fix для cleaning_start_ts |
| 2026-07-12 22:30 | Документация отревизована — оставлены только актуальные файлы |

**Автор:** Matilda (OpenClaw-агент Олега)
**Согласовано:** 2026-07-12 22:35 MSK

---

## 🛡️ ИНЦИДЕНТ 2026-07-13 14:30 — Зомби-фарм SSH-туннелей (FIXED)

### Что случилось

В ночь с 12 на 13 июля Tailscale-соединение `100.108.89.110` стало **нестабильным** (видимо, зависло или relay-схема). SSH-туннели из `skazka-api-tunnel.sh` перестали подключаться, но **процессы `ssh` не умирали** — они зависали на TCP timeout (по умолчанию 2 минуты, но с `ServerAliveInterval=30`).

Из-за трёх источников плодились зомби:
1. `python3 /home/oleg/skazka-tunnel.py` (PID 197871) — главный планировщик
2. Cron: `* * * * * /bin/bash -c '[ "$(ss ... :8010 ...)" = "LISTEN" ] || /home/oleg/skazka-api-tunnel.sh'`
3. Сам `skazka-api-tunnel.sh` в `while true` + `sleep 5`

**К 14:30 накопилось 2 066+ skazka-api-tunnel.sh + 1 032 обёртки.** Память WSL выросла с 2.6 GB до 4.6 GB. **Gateway упал от SIGTERM** (12:00, OOM pressure на уровне WSL-ядра).

### Что сделано

1. ✅ Убит `skazka-tunnel.py` (PID 197871)
2. ✅ Удалена cron-строка watchdog'а `sport = :8010`
3. ✅ Убито ~1814 skazka-api-tunnel.sh + 1030 обёрток
4. ✅ Память восстановлена: 4.6 GB → 1.8 GB
5. ✅ Запущен умный туннель — HTTP 200 на /api/health

### Создан предохранитель (3 уровня)

| Уровень | Файл | Что делает |
|---|---|---|
| **1. Умный туннель** | `/home/oleg/.config/lesnaya-skazka/skazka-tunnel-smart.sh` | `flock` (один экземпляр) + health check + exponential backoff + лимит 5 ошибок → 5 мин пауза |
| **2. Watchdog-guard** | `/home/oleg/.config/lesnaya-skazka/tunnel-watchdog-guard.sh` | Каждые 5 мин считает процессы, если > 10 — алерт в Telegram |
| **3. Systemd unit** | `/home/oleg/.config/systemd/user/skazka-tunnel.service` | `Restart=on-failure`, `MemoryMax=256M`, `CPUQuota=20%` (не активирован, готов) |

### Извлечённый урок

**Tailscale-соединения могут зависать на неопределённое время** (не получают RST). Любой `while true` скрипт с `ssh` без таймаута — **бомба замедленного действия**. Всегда использовать:
- `ConnectTimeout=N` в SSH
- `BatchMode=yes` (без интерактивного ввода)
- `flock` для исключения дублей
- Внешний watchdog с подсчётом процессов

### Документация по предохранителю

Подробнее: см. `memory/2026-07-13.md` раздел "🛡️ ПРЕДОХРАНИТЕЛЬ ОТ ЗОМБИ-ТУННЕЛЕЙ"

**Дата:** 2026-07-13 15:40 MSK
**Автор:** Matilda