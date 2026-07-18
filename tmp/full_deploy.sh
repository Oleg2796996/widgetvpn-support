#!/bin/bash
# Полный деплой Worker Bot "Лесная сказка" — запускать с моего sandbox Олегом.
# Использует /home/oleg/.ssh/id_matilda_vps_eu для подключения.
# Токен бота берётся из /home/oleg/.openclaw/workspace/secrets/telegram-bot.env
# Файлы бота берутся из /home/oleg/room-monitor/collector/

set -e

VPS_HOST="159.255.37.40"
VPS_USER="root"
SSH_KEY="/home/oleg/.ssh/id_matilda_vps_eu"
SSH_OPTS="-i $SSH_KEY -o StrictHostKeyChecking=no -o ConnectTimeout=15 -o BatchMode=yes"
DEPLOY_DIR="/opt/lesnaya-skazka-bot"
ENV_FILE="/etc/lesnaya-skazka-bot.env"
SECRETS_LOCAL="/home/oleg/.openclaw/workspace/secrets/telegram-bot.env"

echo "==> [1/8] Проверка SSH key..."
test -f "$SSH_KEY" || { echo "❌ SSH key не найден: $SSH_KEY"; exit 1; }
chmod 600 "$SSH_KEY"
ssh $SSH_OPTS $VPS_USER@$VPS_HOST "echo OK; hostname" || { echo "❌ SSH не работает"; exit 1; }

echo "==> [2/8] Подготовка VPS (apt + директории + venv)..."
ssh $SSH_OPTS $VPS_USER@$VPS_HOST << 'REMOTE'
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3-venv python3-pip > /dev/null 2>&1 || apt-get install -y -qq python3-venv python3-pip
mkdir -p /opt/lesnaya-skazka-bot/{collector,scripts,logs,data}
mkdir -p /opt/lesnaya-skazka-bot/logs
chmod 755 /opt/lesnaya-skazka-bot /opt/lesnaya-skazka-bot/data /opt/lesnaya-skazka-bot/logs

if [ ! -d /opt/lesnaya-skazka-bot/.venv ]; then
  python3 -m venv /opt/lesnaya-skazka-bot/.venv
fi
cd /opt/lesnaya-skazka-bot
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet aiogram aiohttp sqlalchemy aiosqlite python-dotenv
echo "VPS ready"
REMOTE

echo "==> [3/8] Копирование secrets/telegram-bot.env на VPS..."
scp $SSH_OPTS "$SECRETS_LOCAL" $VPS_USER@$VPS_HOST:$ENV_FILE
ssh $SSH_OPTS $VPS_USER@$VPS_HOST "chmod 600 $ENV_FILE && chown root:root $ENV_FILE"

echo "==> [4/8] Подготовка кода бота на VPS..."

# Создаём файлы на VPS через heredoc
ssh $SSH_OPTS $VPS_USER@$VPS_HOST << 'REMOTE'
set -e

# Конфиг для бота — читает токен из env
cat > /opt/lesnaya-skazka-bot/collector/__init__.py << 'PY'
"""Worker Bot package."""
PY

cat > /opt/lesnaya-skazka-bot/run.sh << 'SH'
#!/bin/bash
# Wrapper для systemd: грузит env файл
set -a
source /etc/lesnaya-skazka-bot.env
set +a
cd /opt/lesnaya-skazka-bot
exec .venv/bin/python3 -m collector.worker_bot
SH
chmod +x /opt/lesnaya-skazka-bot/run.sh

# Копируем БД (если есть локально)
mkdir -p /opt/lesnaya-skazka-bot/data
if [ ! -f /opt/lesnaya-skazka-bot/data/room-monitor.db ]; then
    touch /opt/lesnaya-skazka-bot/data/room-monitor.db
fi

echo "Code stub OK"
REMOTE

echo "==> [5/8] Копирование worker_bot.py и зависимостей через scp..."

# Какие файлы нужны боту:
# - collector/worker_bot.py (главный)
# - collector/database.py
# - collector/cleaning_models.py
# - collector/cleaning_service.py
# - collector/config.py

LOCAL_DIR="/home/oleg/room-monitor/collector"
for f in worker_bot.py database.py cleaning_models.py cleaning_service.py config.py; do
    if [ -f "$LOCAL_DIR/$f" ]; then
        scp $SSH_OPTS "$LOCAL_DIR/$f" $VPS_USER@$VPS_HOST:/opt/lesnaya-skazka-bot/collector/$f
        echo "  ✓ $f"
    else
        echo "  ⚠️ $f not found locally"
    fi
done

# Копируем conftest.py для path setup
if [ -f /home/oleg/room-monitor/conftest.py ]; then
    scp $SSH_OPTS /home/oleg/room-monitor/conftest.py $VPS_USER@$VPS_HOST:/opt/lesnaya-skazka-bot/
fi

echo "==> [6/8] Копирование systemd unit..."
scp $SSH_OPTS /home/oleg/.openclaw/workspace/tmp/lesnaya_bot.service $VPS_USER@$VPS_HOST:/etc/systemd/system/lesnaya-bot.service
ssh $SSH_OPTS $VPS_USER@$VPS_HOST "systemctl daemon-reload && systemctl enable lesnaya-bot"

echo "==> [7/8] Старт бота + проверка..."
ssh $SSH_OPTS $VPS_USER@$VPS_HOST "systemctl restart lesnaya-bot && sleep 3 && systemctl status lesnaya-bot --no-pager"

echo "==> [8/8] Логи (первые 30 строк)..."
ssh $SSH_OPTS $VPS_USER@$VPS_HOST "tail -30 /opt/lesnaya-skazka-bot/logs/bot.out.log /opt/lesnaya-skazka-bot/logs/bot.err.log 2>/dev/null || journalctl -u lesnaya-bot --no-pager -n 30"

echo ""
echo "✅ Деплой завершён!"
echo ""
echo "📋 Проверка:"
echo "   ssh -i $SSH_KEY $VPS_USER@$VPS_HOST 'systemctl status lesnaya-bot'"
echo "   ssh -i $SSH_KEY $VPS_USER@$VPS_HOST 'journalctl -u lesnaya-bot -f'"
echo ""
echo "🧪 Smoke test: напиши боту @WorkerControlSAI_bot команду /start"