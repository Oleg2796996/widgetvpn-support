# 02 — Архитектура «Лесная сказка»

> **TL;DR:** ESP32 → Tailscale Funnel → HP Sensify Glass (uvicorn :8000) → SQLite `sensify.db`. Для бота: VPS skazka_api (:8010) ← HP SSH-туннель (HP :8010) ← HP Sensify Glass proxy. Telegram polling на VPS, worker_bot.py отвечает за housekeeping.

**Snapshot:** 2026-07-17 05:34 UTC
**Compiled by:** Matilda 🦞

---

## 1. Высокоуровневая схема

```
                                          Tailscale Funnel
                            ╔════════════════════════════════════╗
                            ║  https://desktop-l3gkj27.tail7ed80f.ts.net  ║
                            ╚════════════════════════════════════╝
                                              │
                                              ▼
┌──────────────────┐                ┌─────────────────────┐
│ ESP32-S3 +       │                │   HP (WSL Ubuntu)   │
│ LD2410C радар    │                │                     │
│                  │   POST /ingest │ uvicorn :8000       │      SSH local
│ MAC (eFuse) =    │ ─────────────► │ (Sensify Glass)     │      forward :8010
│ GUID платы       │   Tailscale    │   ├─ /api/ingest    │ ──────────────────┐
│                  │   Funnel       │   ├─ /api/dashboard │                   │
│ 1 Hz POST        │                │   └─ /skazka/api/*  │                   │
└──────────────────┘                │        ↓            │                   │
       │                            │ SQLite sensify.db   │                   │
       │                            │ (devices, events,   │                   │
       │                            │  houses)            │                   │
       │                            └─────────────────────┘                   │
       │                                     │                              │
       │                                     │ (нет, это про Dashboard)     │
       │                                     ▼                              ▼
       │                            ┌──────────────────────────────────────────┐
       │                            │ VPS (Frankfurt, hshp.network AS210546)   │
       │                            │ 2.27.1.2:2091 / Tailscale 100.108.89.110 │
       │                            │                                          │
       │                            │ uvicorn :8010 (skazka_api)               │
       │                            │ ├─ /api/health, /api/today               │
       │                            │ ├─ /api/cleanings/stuck                  │
       │                            │ ├─ /api/tasks/stuck ✨ (с 17.07 12:14)  │
       │                            │ ├─ /api/tasks/open                       │
       │                            │ ├─ /api/events/since ✨ (с 17.07 09:05) │
       │                            │ └─ /api/events/recent                    │
       │                            │   ↓                                       │
       │                            │ SQLite sensify.db (188 KB)               │
       │                            │ (workers, houses, cleaning_sessions,     │
       │                            │  guest_stays — manual_status=busy/free   │
       │                            │   синхронизируется с active stays)       │
       │                            │                                          │
       │                            │ worker_bot.py (Telegram polling)         │
       │                            │  → @WorkerControlSAI_bot                 │
       │                            │  → /start /checkin /clean /checkout      │
       │                            │  → /pending /reactivate (admin)          │
       │                            └──────────────────────────────────────────┘
       │
       │
       └─────── WiFi (Captive Portal `SensWifiSetup` для первичной настройки)
```

**Что где живёт (одна строка):**

| Слой | Хост | Сервис | Порт | БД |
|---|---|---|---|---|
| Датчик | ESP32-S3 | LD2410C driver + WiFi | — | — |
| Edge (Sensify Glass) | HP (WSL) | uvicorn `collector.main:app` | 8000 | `sensify.db` (78 MB) |
| Edge (Skazka API) | VPS | uvicorn `collector.skazka_api:app` | 8010 | `sensify.db` (188 KB) |
| Edge (worker_bot) | VPS | `python3 -m collector.worker_bot` | — | та же `sensify.db` |
| Tunnel (Sensify) | HP ↔ Tailnet | Tailscale Funnel | 443 | — |
| Tunnel (Skazka) | HP ↔ VPS | SSH local forward | 8010 | — |
| User (web) | браузер | https://desktop-l3gkj27.tail7ed80f.ts.net/ | 443 | — |
| User (Telegram) | Telegram app | polling | — | — |

---

## 2. HP (172.23.18.163, Tailscale 100.92.49.28)

**Хост:** Windows + WSL2 Ubuntu 24.04, юзер `oleg`.

### 2.1 Сервисы (systemd --user)

| Unit | Описание | ExecStart | Статус |
|---|---|---|---|
| `sensify.service` | Sensify Glass uvicorn :8000 | `python -m uvicorn collector.main:app --host 0.0.0.0 --port 8000` | ✅ active |
| `skazka-tunnel.service` | SSH local forward :8010 → VPS:8010 | `bash /home/oleg/.config/lesnaya-skazka/skazka-tunnel-smart.sh start` | ✅ active |
| **`events-tunnel.service`** ✨ | **SSH reverse :8000 → VPS:8500 (для SensorVerifier)** | `/home/oleg/.config/lesnaya-skazka/start-events-tunnel.sh start` | **✅ active (с 17.07 09:03)** |
| `sensify-tunnel.service` | localtunnel (legacy, не критично) | `npx localtunnel --port 8000 --subdomain oleg-sensify-2026` | active (но не используется) |

**Проверка статусов:**
```bash
systemctl --user is-active sensify skazka-tunnel sensify-tunnel
```

### 2.2 Процессы (live)

| PID | Процесс | Назначение |
|---|---|---|
| 137144 | `openclaw` | **OpenClaw gateway (этот агент, Matilda)** |
| 1150 | `python3 /home/oleg/skazka-tunnel.py` | legacy tunnel (deprecated, но ещё крутится) |
| 1198 | `bash /home/oleg/.config/lesnaya-skazka/skazka-tunnel-smart.sh` | умный SSH-туннель (active) |
| 139988 | `ssh -L 127.0.0.1:8010:127.0.0.1:8010 ... -N -p 2091` | сам SSH-туннель |
| — | uvicorn :8000 | Sensify Glass backend |

### 2.3 Слушающие порты (live)

| Порт | Что | Bind |
|---|---|---|
| 8000 | Sensify Glass | `0.0.0.0` |
| 8010 | Skazka API (через SSH-туннель) | `127.0.0.1` |
| 1883 | MQTT (legacy) | `127.0.0.1` |
| 18789, 18791 | OpenClaw gateway | `127.0.0.1` |
| 443 | Tailscale Funnel | `100.92.49.28` |

### 2.4 Ключевые файлы (HP)

```
/home/oleg/
├── room-monitor/                          # Sensify Glass backend + UI
│   ├── .venv/                            # Python 3.14 venv
│   ├── collector/
│   │   ├── main.py                       # uvicorn entry, /api/ingest, /skazka/api/* proxy
│   │   ├── database.py                   # SQLAlchemy, PRAGMA, models
│   │   ├── sensor_verifier.py            # SensorVerifier (логика для /checkin верификации)
│   │   ├── activity_engine.py
│   │   ├── cleaning_models.py
│   │   ├── cleaning_service.py
│   │   ├── dashboard_api.py
│   │   ├── devices_api.py
│   │   ├── telegram_bot.py               # legacy, НЕ активен (BOT_TOKEN пустой)
│   │   ├── mqtt_publisher.py
│   │   ├── udp_listener.py
│   │   ├── ld2410c_listener.py
│   │   ├── ld2410c_parser.py
│   │   ├── presence_filter.py
│   │   ├── config.py
│   │   ├── alerts.py
│   │   ├── sensors_config.json
│   │   └── ...
│   ├── dashboard/
│   │   ├── index.html                    # Sensify Glass UI (66 KB)
│   │   ├── app.js, style.css
│   │   ├── glass.html
│   │   ├── devices.html
│   │   ├── i18n.json, translations.json
│   │   └── skazka/                       # Skazka dashboard v2
│   │       └── index.html (18 KB)
│   ├── sensify.db                        # SQLite (78 MB) — devices, events, houses
│   ├── sensify.db-wal                    # WAL (4 MB)
│   ├── sensify.db-shm
│   ├── sensify.db.bak.before-zero-out    # 73 MB pre-cleanup
│   ├── sensify.db.bak.2026-07-14         # 77 MB pre-Фаза 1
│   ├── sensify.db.bak.20260706_*.bak     # старые (10-100 MB)
│   ├── restart.log
│   ├── ARCHITECTURE-DECISION.md          # Sensify Glass design
│   └── run.sh, start.sh
│
├── lesnaya-skazka-bot/                   # LEGACY (старый код, не активен)
│   ├── LESNAYA-SKAZKA-ARCH.md            # устарело, не удалено для истории
│   └── collector/                        # устаревшие копии .py
│
├── .config/
│   ├── systemd/user/
│   │   ├── sensify.service               # 446 байт, sensify backend
│   │   ├── skazka-tunnel.service         # 701 байт, SSH-tunnel
│   │   └── sensify-tunnel.service        # 282 байт, localtunnel (legacy)
│   └── lesnaya-skazka/
│       ├── skazka-tunnel-smart.sh        # v2.0, 4985 байт
│       └── tunnel-watchdog-guard.sh      # 3677 байт
│
├── .ssh/
│   ├── id_ed25519_vps                    # ключ Олега для VPS
│   ├── id_ed25519_matilda                # ключ Matilda для VPS
│   └── id_ed25519_vps.pub, ...
│
├── projects/
│   └── ld2410-lesnaya/                   # ESP32 firmware, git repo
│       ├── src/main.cpp, captive.cpp, ...
│       ├── platformio.ini
│       └── .pio/build/esp32-s3/firmware.factory.bin
│
├── .openclaw/workspace/
│   ├── firmware-backups/                 # все .bin
│   │   ├── firmware-v5.bin
│   │   ├── firmware-v6-captive-portal.bin
│   │   ├── firmware-v6.1.0-*.bin (8 вариантов)
│   │   ├── firmware-v6.2-captive-html.bin
│   │   ├── firmware-v6.3-mac-auto-reg.bin
│   │   ├── firmware-v6.3.1-efuse-mac.bin
│   │   ├── firmware-v6.3.2-efuse-mac-le.bin  # рабочий
│   │   └── firmware-v6.3.2-efuse-mac-le.factory.bin  # GOLDEN BUILD
│   ├── pilot-docs/                       # ЭТА ДОКУМЕНТАЦИЯ
│   ├── memory/YYYY-MM-DD.md              # daily
│   ├── MEMORY.md                         # long-term
│   ├── SENS_PLAN.md
│   ├── AGENTS.md, IDENTITY.md, SOUL.md, USER.md
│   ├── HEARTBEAT.md
│   └── TOOLS.md
│
└── [скрипты]
    ├── auto-recovery.sh
    ├── skazka-tunnel.py                  # legacy
    ├── start-skazka-tunnel.sh            # legacy
    ├── start-all-services.sh
    └── setup-tailscale-funnel.sh
```

---

## 3. VPS (2.27.1.2:2091, Tailscale 100.108.89.110)

**Хост:** Ubuntu 24.04, юзер `openclaw`, реселлер hshp.network (Hetzner), AS210546, Frankfurt.

### 3.1 Сервисы (systemd)

| Unit | Описание | ExecStart | Статус |
|---|---|---|---|
| `lesnaya-worker-bot.service` | Telegram-бот | `python3 -m collector.worker_bot` | ✅ active |
| `lesnaya-api.service` | Skazka API (uvicorn :8010) | `python3 -m uvicorn collector.skazka_api:app --host 0.0.0.0 --port 8010` | ✅ active |

**Проверка:**
```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 \
  'sudo systemctl is-active lesnaya-api lesnaya-worker-bot'
```

### 3.2 Процессы (live, на 2026-07-17 05:30)

| PID | Процесс | Назначение |
|---|---|---|
| 709 | uvicorn `collector.skazka_api:app` | Skazka API :8010 |
| 712 | debtbot | **ОЛЕГА, НЕ ТРОГАТЬ** (`/home/openclaw/.openclaw/state/venv-debtbot/`) |
| 5892 | `python3 -m collector.worker_bot` | Telegram-бот |

### 3.3 Ключевые файлы (VPS)

```
/home/openclaw/
├── lesnaya-skazka-bot/                   # АКТИВНЫЙ КОД
│   ├── venv/                             # Python 3.12 venv
│   ├── collector/
│   │   ├── worker_bot.py                 # ⭐ ГЛАВНЫЙ ФАЙЛ (72 KB) — Telegram-бот
│   │   ├── skazka_api.py                 # ⭐ FastAPI для skazka dashboard
│   │   ├── sensor_verifier.py            # SensorVerifier (логика верификации)
│   │   ├── activity_engine.py
│   │   ├── cleaning_models.py
│   │   ├── cleaning_service.py
│   │   ├── database.py
│   │   ├── presence_filter.py
│   │   ├── events_proxy.py
│   │   └── config.py
│   ├── data/
│   │   ├── sensify.db                    # ⭐ SQLite 188 KB — workers, houses, sessions
│   │   └── sensify.db.before-full-clean-20260712-1926  # 143 KB, pre-cleanup
│   ├── logs/
│   │   └── worker_bot.log                # лог бота
│   └── requirements.txt
│
├── .openclaw/state/venv-debtbot/         # ⛔ DEBTBOT ОЛЕГА, НЕ ТРОГАТЬ
│   ├── bot.py
│   └── ...
│
└── .ssh/authorized_keys                  # pubkeys Matilda + Олега
```

### 3.4 Слушающие порты (live, VPS)

| Порт | Что |
|---|---|
| 22 (sshd) | SSH (для туннеля) |
| 2091 | SSH (primary, для Олега) |
| 8010 | Skazka API (uvicorn) |

### 3.5 БД: что есть и что где

| БД | Хост | Размер | Таблицы | Контент |
|---|---|---|---|---|
| `sensify.db` (HP) | `/home/oleg/room-monitor/` | 78 MB | `devices`, `events`, `houses` (3 строки) | Сырые данные датчиков, 274 541 events |
| `sensify.db` (VPS) | `/home/openclaw/lesnaya-skazka-bot/data/` | 188 KB | `owners`, `workers`, `houses`, `cleaning_sessions`, `guest_stays`, `rooms`, `tasks` | Бизнес-данные housekeeping |

**⚠️ ЭТО РАЗНЫЕ БД с одинаковым именем!** Houses в обеих, но это разные таблицы. **Не путать.**

### 3.6 Workers (VPS БД)

| id | full_name | telegram_id | is_active | is_admin | Назначение |
|---|---|---|---|---|---|
| 1 | Олег Коновалов | 338690918 | 1 | 1 | Владелец, admin |
| 2 | Иванов Иван | 6455088925 | 1 | 0 | Горничная |

### 3.7 Houses (VPS БД)

| id | name | code | room_id | node_id |
|---|---|---|---|---|
| 1 | Домик 1 | dom1 | r001 | 1 |
| 2 | Домик 2 | dom2 | r002 | 2 |

---

## 4. Сеть: что как идёт

### 4.1 ESP32 → Sensify Glass (POST /ingest)

```
ESP32-S3 (WiFi-клиент)
  └─ POST https://desktop-l3gkj27.tail7ed80f.ts.net/ingest
     Headers: Content-Type: application/json
     Body: {source, node_id, room_id, mac, presence, distance_m, motion_energy,
            static_energy, detection_resolution_cm, gates_motion, gates_static}
       │
       ▼
Tailscale Funnel (Tailscale-сервер, public)
  └─ 443/HTTPS
       │
       ▼
HP uvicorn :8000 (FastAPI, main.py:307)
  └─ POST /ingest → add_or_update_device_by_mac() → INSERT INTO events
       │
       ▼
SQLite sensify.db (HP)
```

**Латентность:** ~500ms (Funnel + обработка). Норма: 320-620ms.
**Период:** 1 Hz (плата агрегирует 4 read'а в 1 POST/сек).
**Размер payload:** ~320 bytes.

### 4.2 Браузер → Skazka dashboard (read)

```
Браузер (Олег/Игорь)
  └─ GET https://desktop-l3gkj27.tail7ed80f.ts.net/skazka/
       │
       ▼
Tailscale Funnel
       │
       ▼
HP uvicorn :8000 → @app.get("/skazka/") → FileResponse("dashboard/skazka/index.html")
       │
       ▼ (browser загрузил HTML, теперь дёргает API)
GET https://desktop-l3gkj27.tail7ed80f.ts.net/skazka/api/today
       │
       ▼
HP uvicorn :8000 → @app.api_route("/skazka/api/{path:path}") → SKAZKA_API_BASE
       │
       ▼
http://127.0.0.1:8010/api/today (HP local)
       │
       ▼
SSH-туннель (skazka-tunnel-smart.sh) → VPS :8010
       │
       ▼
uvicorn collector.skazka_api:app → SQLAlchemy → SQLite sensify.db (VPS)
       │
       ▼ (ответ идёт обратно тем же путём)
Браузер
```

### 4.3 Telegram → worker_bot (polling)

```
@WorkerControlSAI_bot
  └─ Update от api.telegram.org (polling)
       │
       ▼
VPS worker_bot.py (aiogram 2.x)
  └─ handler по команде
       │
       ▼
SQLite sensify.db (VPS, 188 KB)
```

**Polling interval:** ~3 sec. Если не получает ответ — restart loop в systemd.

### 4.4 NAT: 2.27.1.2 vs 100.108.89.110

**`2.27.1.2:2091`** (public IP через NAT) — прокидывает ТОЛЬКО 22/2091/80/443/1194.
**`100.108.89.110:22`** (Tailscale) — стабильный канал, **не банится fail2ban** (Tailscale IP в whitelist).

**Правило:** для SSH и обычных операций — **оба работают**. Рекомендую **Tailscale** (`100.108.89.110`) как primary — fail2ban не банит.

**fail2ban** на VPS банит IP на 1 час после 5 неудачных SSH. Не спамить!

### 4.5 events-tunnel: HP:8000 → VPS:8500 (для SensorVerifier) ✨

**Зачем:** SensorVerifier (в `worker_bot.py` на VPS) нужен доступ к `/api/events` на HP — чтобы проверить motion/presence в окне верификации (5 мин). HP:8000 — приватный, Tailscale Funnel не подходит (для public UI, не для private API). Решение — **reverse SSH tunnel** с HP на VPS.

**Схема:**
```
worker_bot (VPS, в collector/sensor_verifier.py)
  └─ fetch_events_from_hp(rid, start_ts, end_ts)
       └─ GET http://127.0.0.1:8500/api/events/since?room_id=...&since=...  (VPS localhost)
            │
            ▼ (SSH reverse tunnel: -R 0.0.0.0:8500:127.0.0.1:8000)
       HP uvicorn :8000
            └─ /api/events/since → database.get_events_since()  (без duplicate suppression)
                 └─ SQLite sensify.db (HP)
```

**Скрипт:** `/home/oleg/.config/lesnaya-skazka/start-events-tunnel.sh` (v2.0, с 17.07 09:03).
**Systemd unit:** `/home/oleg/.config/systemd/user/events-tunnel.service` (RemainAfterExit, Restart=on-failure, RestartSec=30).
**Управление:**
```bash
systemctl --user status events-tunnel       # active (exited) — PID живёт
/home/oleg/.config/lesnaya-skazka/start-events-tunnel.sh status
/home/oleg/.config/lesnaya-skazka/start-events-tunnel.sh restart
```

**Что было до фикса (legacy, 14.07–17.07):** скрипт был нацелен на deprecated VPS `159.255.37.40`. После миграции на `100.108.89.110` (16.07) туннель перестал работать, но это не всплыло сразу — потому что в пилоте не было check_in verification. 17.07 08:35 — бот начал выдавать «No events in window» при checkout, потому что SensorVerifier не мог дотянуться до HP API. Fix: см. **[05-restart-recovery.md](./05-restart-recovery.md)** §2.6.

**Endpoint `/api/events/since` (HP, с 17.07 09:05):**

- `GET /api/events/since?room_id=Домик 1&since=2026-07-17T08:55:00Z&limit=2000`
- Без duplicate suppression (в отличие от `/api/events`, который давит одинаковые подряд).
- Возвращает все events от `since` до now, отсортированные по ts ASC.
- Использует `database.get_events_since()` в `room-monitor/collector/database.py`.

**Важно:** `ts` в БД хранится как `2026-07-17 05:55:00` (с пробелом, не с `T`). `get_events_since` конвертирует входящий `since` из ISO (`T`) в формат БД, иначе SQLAlchemy строковое сравнение не сработает.

---

## 5. Backup-логика (где что лежит для восстановления)

### 5.1 Firmware
- **`/home/oleg/.openclaw/workspace/firmware-backups/firmware-v6.3.2-efuse-mac-le.factory.bin`** — **GOLDEN BUILD** (1,183,280 bytes). Это то, что залито в обе платы.
- `/home/oleg/projects/ld2410-lesnaya/.pio/build/esp32-s3/firmware.factory.bin` — копия после сборки.

### 5.2 БД
- **HP sensify.db:** `sensify.db.bak.before-zero-out` (73 MB) — pre-Фаза 2+3 (с мусором, но полная история). `sensify.db.bak.2026-07-14` (77 MB) — pre-Фаза 1.
- **VPS sensify.db:** `sensify.db.before-full-clean-20260712-1926` (143 KB) — pre-cleanup.

### 5.3 UI
- HP `dashboard/index.html.bak.2026-07-14-23-32` (до 3 UI фиксов).
- HP `dashboard/index.html.bak.2026-07-14-23-58` (до REFRESH_MS=1000).
- HP `dashboard/skazka/index.html.bak-16.07-*` (4 бэкапа за 16.07).

### 5.4 Код
- `worker_bot.py.bak-17.07-deact-guard` (на VPS) — до добавления `is_active` guard.
- `worker_bot.py.bak-17.07-stuck-revert` (на VPS) — до revert /stuck.
- ESP32 firmware — git tags в `/home/oleg/projects/ld2410-lesnaya/`.

Подробно — [06-backups.md](./06-backups.md).

---

## 6. Что изменилось с 13-current-architecture.md (legacy doc)

`13-current-architecture.md` (43 KB) — **огромный**, но **содержит ошибки**:

1. ❌ Утверждал, что "OpenClaw gateway" на VPS. **НЕ ТАМ** — он на HP (этот процесс).
2. ❌ Утверждал, что `/api/houses` endpoint есть. **404 на самом деле**.
3. ❌ Некоторые §3.3 SensorVerifier on VPS — **не соответствует** (был частично перенесён).
4. ❌ Говорил, что "/reactivate endpoint добавлен" — **на самом деле это Telegram-команда**, не HTTP endpoint.

`13-current-architecture.md` оставлен в pilot-docs/ как **legacy reference**. Новые доки (00-11) — канон.

---

## 7. Дополнительные ссылки

- [03-firmware.md](./03-firmware.md) — прошивка ESP32-S3
- [04-bot.md](./04-bot.md) — worker_bot
- [05-restart-recovery.md](./05-restart-recovery.md) — restart HP, VPS, usbipd
- [06-backups.md](./06-backups.md) — backup-локации
- [07-footguns.md](./07-footguns.md) — грабли
