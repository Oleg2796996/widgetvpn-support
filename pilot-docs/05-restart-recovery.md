# 05 — Restart & Recovery: HP, VPS, usbipd, Tailscale

> **TL;DR:** При падении: сначала проверить статус, потом рестартить, потом смотреть логи. **Самый частый сценарий** — ребут HP (там крутится Sensify Glass + туннель к VPS).

**Snapshot:** 2026-07-17 05:34 UTC
**Compiled by:** Matilda 🦞

---

## 1. Быстрая диагностика (что проверить сразу)

```bash
# === HP side ===
# 1. Слушающие порты
ss -tln | grep -E ":8000|:8010|:1883|:18789"
# 2. Сервисы
systemctl --user is-active sensify skazka-tunnel events-tunnel
# 3. Tailscale
sudo tailscale status
# 4. ESP32 в WSL
ls /dev/ttyACM*
# 5. Публичный smoke test
curl -sI -m 5 https://desktop-l3gkj27.tail7ed80f.ts.net/ | head -1
# 6. events-tunnel (HP → VPS:8500) — для SensorVerifier
/home/oleg/.config/lesnaya-skazka/start-events-tunnel.sh status

# === VPS side ===
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 'sudo systemctl is-active lesnaya-api lesn-api lesnaya-worker-bot'
# 2. API health
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 'curl -s http://127.0.0.1:8010/api/health'
# 3. Бот в логах
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 'tail -n 20 /home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log'
```

---

## 2. Перезапуск HP (172.23.18.163, WSL)

### 2.1 Рестарт конкретного сервиса

```bash
# Sensify Glass uvicorn
systemctl --user restart sensify
systemctl --user status sensify

# SSH-туннель к VPS
systemctl --user restart skazka-tunnel
systemctl --user status skazka-tunnel

# localtunnel (legacy)
systemctl --user restart sensify-tunnel
systemctl --user status sensify-tunnel
```

### 2.2 Рестарт WSL (если services не помогают)

Из **PowerShell Windows** (от юзера, не admin):
```powershell
wsl --shutdown
wsl                  # запустит заново
```

Или **из WSL:**
```bash
# Попросить Windows выключить WSL
# (это не сделать напрямую из WSL)
# Обычно: Пуск → ПКМ "Ubuntu" → Перезагрузка
```

### 2.3 Ребут всего HP (Windows + WSL)

⚠️ **ПОСЛЕ РЕБУТА HP СЛЕТАЕТ:**
- `usbipd bind` (нужен админ на Windows)
- Tailscale IP может смениться (но 100.92.49.28 стабильный)
- SSH-туннель авто-восстановится через systemd --user (если `enable` сделан)
- Sensify Glass uvicorn авто-восстановится

**Шаги после ребута:**
1. Войти в WSL.
2. `systemctl --user status` — все ли сервисы поднялись.
3. Если `skazka-tunnel` failed — `systemctl --user restart skazka-tunnel`.
4. `ls /dev/ttyACM*` — если ESP32 должна быть видна, но `ttyACM*` пусто:
   - На Windows: `usbipd list`, `usbipd bind --busid X-Y`, `usbipd attach --wsl --busid X-Y` (нужен admin).

### 2.4 Если HP не поднимается

- **Windows синий экран / kernel panic:** не наша зона.
- **WSL не стартует:** `wsl --status`, `wsl --update`, `wsl --set-default-version 2`.
- **Tailscale не подключается:** `sudo tailscale up`, проверить Tailscale account.

### 2.5 Tailscale Funnel не работает

```bash
sudo tailscale status
sudo tailscale funnel --bg 8000
# Если "sudo: A terminal is required to authenticate":
# → войти в Tailscale в браузере, авторизовать
```

**Funnel-правила на HP:**
```bash
ls /home/oleg/funnel-rules/  # 2 июл, может быть устарело
cat /home/oleg/funnel-rules/*.json 2>/dev/null
```

### 2.6 events-tunnel (HP:8000 → VPS:8500) не работает ✨

**Симптомы:** worker_bot на VPS выдаёт "No events in window" / "sensor may be down", хотя в HP БД events есть. Или `Connection refused [Errno 111]` в `worker_bot.log` на строке про `/api/events`.

**Диагностика:**
```bash
# 1. Локально на HP — туннель жив?
/home/oleg/.config/lesnaya-skazka/start-events-tunnel.sh status
#   Ожидание: "VPS :8500: ALIVE OK"

# 2. На VPS — порт 8500 слушает?
ssh -i /home/oleg/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 'ss -tln | grep 8500'
#   Ожидание: "LISTEN 127.0.0.1:8500"

# 3. С VPS дёрнуть API через туннель
ssh -i /home/oleg/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 \
  "curl -s 'http://127.0.0.1:8500/api/events/since?room_id=Домик+1&since=2026-07-17T08:55:00&limit=10' | head -c 200"
#   Ожидание: {"count": ..., "events": [...]} (не 0)
```

**Фикс:**
```bash
# Вариант А — systemd restart
systemctl --user restart events-tunnel
sleep 2
/home/oleg/.config/lesnaya-skazka/start-events-tunnel.sh status

# Вариант Б — ручной start (если systemd сломан)
/home/oleg/.config/lesnaya-skazka/start-events-tunnel.sh start
```

**Если упорно мёртвый:** возможно ключ `id_ed25519_vps` повреждён. Проверить `ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 'echo OK'`.

**См. также:** **[02-architecture.md](./02-architecture.md)** §4.5 (схема) и **[04-bot.md](./04-bot.md)** §4.1 (SensorVerifier).

---

## 3. Перезапуск VPS (2.27.1.2:2091)

### 3.1 Рестарт конкретного сервиса

```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110

sudo systemctl status lesnaya-api
sudo systemctl restart lesnaya-api
sudo systemctl status lesnaya-api

sudo systemctl status lesnaya-worker-bot
sudo systemctl restart lesnaya-worker-bot
sudo systemctl status lesnaya-worker-bot
```

### 3.2 Ребут VPS

```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
sudo reboot
# Через ~60 сек:
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
# Проверить:
sudo systemctl status lesnaya-api lesnaya-worker-bot
```

**⚠️ После ребута VPS:**
- OpenClaw gateway НЕ запустится (его там нет, **НЕ НУЖЕН**).
- Tailscale поднимется автоматически, IP `100.108.89.110` сохранится.
- fail2ban обнулится (бан IP снимется через ребут).
- debtbot Олега поднимется автоматически (`/home/openclaw/.openclaw/state/venv-debtbot/`).

**Был случай (2026-07-17 04:36):** ребут VPS восстановил связь worker_bot с Telegram API.

### 3.3 fail2ban бан

**Симптом:** `Connection refused` или `Connection closed` при SSH.

**Проверка:**
```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 'sudo fail2ban-client status sshd'
# Если в бан-листе есть наш IP — бан снимется через 1 час автоматически.
```

**Workaround:** использовать Tailscale IP (`100.108.89.110`) — fail2ban его **не** банит (Tailscale IP в whitelist).

**Не спамить:** 5 неудачных SSH → бан на 1 час. Если ключ не работает — НЕ спамить, проверить `ssh -v` и `ls -la ~/.ssh/id_ed25519_vps`.

### 3.4 VPS не отвечает

1. Проверить из браузера: `https://hshp.network/` или проверить у Олега другой способ (DigitalOcean, Vultr, Hetzner status).
2. Если VPS мёртв — **это серьёзно**, восстановление через саппорт hshp.network.
3. **Backup worker_bot.py** хранится только на VPS, поэтому критично делать свой backup перед изменениями.

---

## 4. usbipd (ESP32 ↔ WSL)

### 4.1 Проблема: `/dev/ttyACM*` пустой

**Причина:** после ребута HP или перетыка USB платы `bind` слетел.

**Решение (нужен admin на Windows):**
1. Открыть PowerShell от администратора.
2. `usbipd list` — найти ESP32 (обычно BUSID 3-4, vendor "Espressif" или "Silicon Labs").
3. `usbipd bind --busid 3-4`.
4. `usbipd attach --wsl --busid 3-4`.
5. В WSL: `ls /dev/ttyACM*` — должен появиться.

**У Ирины нет admin прав** — поэтому `bind` делает Олег.

### 4.2 Плата в boot loop → USB слетает

Если плата в boot loop, USB enumeration слетает, `usbipd attach` отвалится.

**Решение:**
1. Вытащить-воткнуть USB платы.
2. `usbipd list` — проверить, что плата есть.
3. `usbipd attach --wsl --busid X-Y` заново.
4. В WSL: `ls /dev/ttyACM*`.

### 4.3 Несколько плат одновременно

Если подключены 2 платы (Домик 1 + Домик 2):
- WSL видит как `/dev/ttyACM0` и `/dev/ttyACM1`.
- `usbipd list` покажет обе.
- Можно прошивать по одной (отключить вторую, прошить первую, переключить).

---

## 5. Tailscale

### 5.1 HP Tailscale

```bash
sudo tailscale status
# 100.92.49.28 desktop-l3gkj27  linux  -
# 100.108.89.110 vps-oleg  linux  -

sudo tailscale ping 100.108.89.110
# pong from vps-oleg (100.108.89.110) via DERP in 53ms
```

**Если Tailscale упал:**
```bash
sudo tailscale up
sudo tailscale set --operator=$USER   # если ACL запрещают
```

### 5.2 VPS Tailscale

```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
sudo tailscale status
# Должен быть HP (100.92.49.28) и сам VPS (100.108.89.110).
```

### 5.3 Funnel

**Funnel = Tailscale-фича, открывает порт в public.**

```bash
# HP
sudo tailscale funnel --bg 8000
sudo tailscale funnel status
# Available services on the machine:
# - https://desktop-l3gkj27.tail7ed80f.ts.net
#   |-- /skazka (代理) http://127.0.0.1:8000
#   |-- /api/* (代理) http://127.0.0.1:8000
```

**Если Funnel упал:**
- Funnel enabled? `sudo tailscale set --funnel=on`.
- Tailscale account активен? Проверить в браузере.

---

## 6. Сценарии: что делать в каждом

### 6.1 "Sensify Glass не отвечает (502/timeout)"

1. `systemctl --user status sensify` — упал?
2. `journalctl --user -u sensify -n 30 --no-pager` — почему упал?
3. Если "Address already in use" — `ss -tln | grep 8000` — какой процесс держит.
4. `kill -9 <pid>; systemctl --user restart sensify`.
5. `tail -n 30 /home/oleg/room-monitor/logs/sensify_systemd.log` — runtime errors.

### 6.2 "Бот не отвечает в Telegram"

1. `ssh ... 'sudo systemctl status lesnaya-worker-bot'` — упал?
2. `ssh ... 'tail -n 30 /home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log'` — почему.
3. Если `TelegramNetworkError: Request timeout`:
   - `curl -m 5 -sI https://api.telegram.org/` — есть ли связь.
   - Если timeout — ребут VPS.
4. `ssh ... 'sudo systemctl restart lesnaya-worker-bot'`.
5. Подождать 10 сек, проверить `/start`.

### 6.3 "Skazka dashboard не показывает данные"

1. `curl -sI -m 5 https://desktop-l3gkj27.tail7ed80f.ts.net/skazka/` — 200?
2. `curl -sI -m 5 https://desktop-l3gkj27.tail7ed80f.ts.net/skazka/api/health` — 200?
3. Если 502/timeout:
   - HP `systemctl --user status skazka-tunnel` — упал туннель?
   - `ssh ... 'sudo systemctl status lesnaya-api'` — упал API?
4. `journalctl --user -u skazka-tunnel -n 30` — почему.

### 6.4 "Плата перестала слать данные"

1. `ls /dev/ttyACM*` — плата видна в WSL?
2. Если пусто — `usbipd list` + `bind` + `attach` (см. §4.1).
3. Если есть — `~/.platformio/penv/bin/pio device monitor --port /dev/ttyACM0` — что в serial output.
4. Если в serial `invalid header` / reset loop — перепрошить factory bin.
5. Если в serial OK, но данных нет — проверить WiFi (Captive Portal настройки).

### 6.5 "Tailscale Funnel не работает"

1. `sudo tailscale status` — обе машины в tailnet.
2. `sudo tailscale funnel --bg 8000` — открыть 8000.
3. `curl -sI -m 5 https://desktop-l3gkj27.tail7ed80f.ts.net/` — должен быть 200.
4. Если 404/502 — Funnel-правила в Tailscale ACL.

### 6.6 "VPS недоступен"

1. Из браузера проверить, не упал ли hshp.network (это реселлер, иногда падает).
2. Подождать 5-10 мин.
3. `ssh -o ConnectTimeout=5 -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110` — Tailscale как fallback.
4. Если оба канала мертвы — саппорт hshp.network.

### 6.7 "После ребута HP всё слетело"

1. Войти в WSL.
2. `systemctl --user daemon-reload` (если service-файлы менялись).
3. `systemctl --user status` — какие упали.
4. `systemctl --user restart sensify skazka-tunnel`.
5. `ls /dev/ttyACM*` — есть ли платы.
6. Если плата не видна — `usbipd bind/attach` (см. §4).
7. `curl -sI -m 5 https://desktop-l3gkj27.tail7ed80f.ts.net/` — проверить публично.

---

## 7. Автоматизация (что есть)

### 7.1 HP: `auto-recovery.sh`

`/home/oleg/auto-recovery.sh` (6639 bytes) — авто-recovery скрипт. Запускать вручную:
```bash
bash /home/oleg/auto-recovery.sh
```

### 7.2 HP: `skazka-tunnel-smart.sh`

`/home/oleg/.config/lesnaya-skazka/skazka-tunnel-smart.sh` — **умный** туннель с:
- flock (один экземпляр)
- health check через `/api/health`
- exponential backoff (5→10→30→60с)
- 5 ошибок подряд → 5 мин пауза

**Управление:**
```bash
systemctl --user status skazka-tunnel
systemctl --user restart skazka-tunnel
```

### 7.3 VPS: systemd auto-restart

Сервисы `lesnaya-api` и `lesnaya-worker-bot` имеют `Restart=on-failure, RestartSec=10`. Если упадут — systemd поднимет через 10 сек.

**Если упали 3 раза за 60 сек** (StartLimitBurst=3) — перестанут пытаться, лечить руками.

---

## 8. Что делать, если ВСЁ упало

**План Б (всё мертво):**

1. **HP локально:** Sensify Glass UI можно открыть `http://127.0.0.1:8000/` (без Funnel).
2. **VPS локально:** Skazka dashboard недоступен (нужен туннель).
3. **Telegram бот:** polling идёт, но `/start` и т.д. работают (если VPS жив).
4. **Ребут HP** — восстановит Funnel, туннель, uvicorn.
5. **Ребут VPS** — восстановит Telegram-связь, API, бот.

**Recovery time:**
- HP ребут: 2-3 мин.
- VPS ребут: 1-2 мин.
- usbipd re-bind: 30 сек.
- Captive Portal перенастройка: 2-3 мин (Олег руками с телефона).
- Прошивка платы: 5-7 мин.

---

## 9. Где смотреть логи

| Что | Путь |
|---|---|
| Sensify Glass (HP) | `journalctl --user -u sensify` + `/home/oleg/room-monitor/logs/sensify_systemd.log` |
| worker_bot (VPS) | `journalctl -u lesnaya-worker-bot` + `/home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log` |
| skazka_api (VPS) | `journalctl -u lesnaya-api` + stdout в journal |
| skazka-tunnel (HP) | `journalctl --user -u skazka-tunnel` + `/home/oleg/logs/skazka-tunnel-smart.log` |
| Tailscale | `journalctl -u tailscaled` |
| fail2ban (VPS) | `sudo fail2ban-client status sshd` + `journalctl -u fail2ban` |

---

## 10. См. также

- [02-architecture.md](./02-architecture.md) — общая схема
- [03-firmware.md](./03-firmware.md) — прошивка ESP32
- [04-bot.md](./04-bot.md) — бот
- [07-footguns.md](./07-footguns.md) — типичные грабли
