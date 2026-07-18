#!/bin/bash
# Деплой Worker Bot "Лесная сказка" на VPS Frankfurt (159.255.37.40)
# Запускать с MacBook: bash deploy_lesnaya_bot.sh
# Подключение уже работает через SSH key auth (id_ed25519)

set -e

VPS="root@159.255.37.40"
DEPLOY_DIR="/opt/lesnaya-skazka-bot"
SERVICE_NAME="lesnaya-bot"

echo "==> Подключение к VPS $VPS"
ssh "$VPS" << 'EOF'
set -e

echo "--- 1/9 Окружение ---"
hostname
python3 --version
df -h / | tail -1

echo "--- 2/9 Системные пакеты ---"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3-venv python3-pip rsync > /dev/null
echo "OK"

echo "--- 3/9 Создаём директории ---"
mkdir -p /opt/lesnaya-skazka-bot/{collector,scripts,logs,data}
chmod 755 /opt/lesnaya-skazka-bot
echo "OK"

echo "--- 4/9 Создаём venv ---"
cd "$DEPLOY_DIR" || exit 1
python3 -m venv .venv
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet aiogram aiohttp sqlalchemy aiosqlite python-dotenv
echo "Installed:"
.venv/bin/pip list 2>/dev/null | grep -iE 'aiogram|aiohttp|sqlalchemy|aiosqlite|dotenv'

echo "--- 5/9 Проверяем что бот-файлы уже на месте ---"
ls -la /opt/lesnaya-skazka-bot/collector/worker_bot.py 2>&1 || echo "WAITING: files need to be uploaded"

echo "--- 6/9 Systemd unit ---"
cat > /etc/systemd/system/lesnaya-bot.service <<'UNIT'
[Unit]
Description=Lesnaya Skazka Worker Bot (Telegram)
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/lesnaya-skazka-bot
ExecStart=/opt/lesnaya-skazka-bot/.venv/bin/python3 -m collector.worker_bot
EnvironmentFile=/etc/lesnaya-skazka-bot.env
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal
SyslogIdentifier=lesnaya-bot

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
echo "unit created"

echo "--- 7/9 Health check stub ---"
# TBD: заполнить после загрузки файлов
echo "DEPLOY_READY" > /opt/lesnaya-skazka-bot/DEPLOY_STATE
cat /opt/lesnaya-skazka-bot/DEPLOY_STATE
EOF

echo "==> Подготовка VPS завершена"
echo ""
echo "ТЕПЕРЬ:"
echo "1. Скопируй secrets/telegram-bot.env на VPS:"
echo "   scp /home/oleg/.openclaw/workspace/secrets/telegram-bot.env root@159.255.37.40:/etc/lesnaya-skazka-bot.env"
echo "   ssh root@159.255.37.40 'chmod 600 /etc/lesnaya-skazka-bot.env'"
echo ""
echo "2. Запусти deploy_files.sh (я пришлю отдельно)"
echo "   - скопирует worker_bot.py + БД + cleaning_models.py + cleaning_service.py + database.py"
echo ""
echo "3. Стартуй бота:"
echo "   ssh root@159.255.37.40 'systemctl enable --now lesnaya-bot && systemctl status lesnaya-bot'"
echo ""
echo "4. Логи:"
echo "   ssh root@159.255.37.40 'journalctl -u lesnaya-bot -f'"