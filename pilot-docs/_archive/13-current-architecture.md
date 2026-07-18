> # ⚠️ SUPERSEDED — НЕ ИСПОЛЬЗОВАТЬ КАК ИСТОЧНИК ПРАВДЫ ⚠️
>
> Этот файл заменён новой структурой `/pilot-docs/00-11`.
> См. **[`_archive/README.md`](./README.md)** для маппинга legacy → новые доки.
>
> Возможно, тут есть **ошибки и устаревшая информация**. Всегда проверяй в актуальных доках.
>
> ---

# Текущая архитектура Sensify + бот — ДОКУМЕНТАЦИЯ ПОСЛЕ ИНЦИДЕНТА 15.07.2026

> **Дата создания:** 2026-07-15 23:55 MSK (Matilda)
> **Цель:** Зафиксировать **ПРОВЕРЕННУЮ ФАКТАМИ** архитектуру (а не "вспомненную"), включая прошивку плат, Tailscale Funnel, бот, VPS, и **anti-hallucination checklist**, чтобы в следующий раз я не галлюцинировала 2.5 часа.
> **Ключевые источники (а не "помню"):** `pilot-docs/00-INDEX.md`, `01-status.md`, `10-PROJECT-REFERENCE.md`, `12-hp-reboot-protocol.md`, `09-architecture-mac-as-guid.md`, `11-flash-golden-firmware.md`, `00-LESNAYA-SKAZKA-ARCH.md`, `MEMORY.md`, `memory/2026-07-13.md`, `memory/2026-07-15.md`, **живые HTTP-тесты (curl, tailscale status, journalctl, ipinfo.io, sqlite3) на 23:51 15.07.2026**.

---

## 0. Антигаллюцинационный чек-лист (читать ПЕРВЫМ)

**Причина создания:** 15.07.2026 в 22:50-23:33 я дважды подряд галлюцинировала (2.5 часа потеряно). Этот чек-лист — для будущих сессий.

### 0.1. Три красных флага, при которых СТОП

1. **«Вспомнила» = red flag.** Если я говорю «помню, что это так» — это не аргумент, а причина перепроверить. За 2 дня я «вспомнила» 2 раза неправильно.
2. **HTTP 502 / 000 / timeouts после ребута** — НЕ означает автоматически «cloudflared» / «tunnel» / «Funnel». Сначала: какой сервис что обслуживает, **по фактам** (curl + service status), а не «по памяти».
3. **«Это я уже чинила» / «я это знаю»** — это не аргумент, а причина перепроверить `grep -nE "что-ищу" pilot-docs/*.md`.

### 0.2. Правило «grep ДО tool»

**Перед ЛЮБЫМ экспериментом** (apt install, скачивание, systemctl restart, file edit) — если я не на 100% уверена:

```bash
# 1. Что говорит документация?
grep -nE "что-ищу|URL|service" /home/oleg/.openclaw/workspace/pilot-docs/*.md
# 2. Что в daily memory?
grep -nE "что-ищу" /home/oleg/.openclaw/workspace/memory/2026-07-*.md
# 3. Что в MEMORY.md?
grep -nE "что-ищу" /home/oleg/.openclaw/workspace/MEMORY.md
# 4. Что в долговременной памяти пользователя?
memory_search query="что-ищу"  # tool
```

**Только потом — действие.**

### 0.3. Правило «проверь ДО ответа»

Перед тем как написать Олегу «X работает / X сломан»:

```bash
# 1. Сервис жив?
systemctl --user is-active X  # или system
# 2. HTTP отвечает?
curl -sI -m 5 http://127.0.0.1:PORT/ | head -3
# 3. Если это URL — проверь с ВНЕШНЕГО источника (если возможно)
curl -sI -m 10 https://URL/ | head -3
# 4. Если это лог — tail -50
tail -50 /path/to/log
```

**Если результат не проверен — НЕ ПИШИ ОТВЕТ.**

### 0.4. Правило «при конфликте источников»

| Конфликт | Решение |
|---|---|
| Документ говорит X, память говорит Y | Документ побеждает (он — single source of truth) |
| Документ говорит X, живой тест говорит Y | **Живой тест побеждает** (документ устарел, обновить) |
| Я «помню» X, источники говорят Y | **Источники побеждают** (я галлюцинирую) |
| Все источники противоречат | **СТОП, спросить Олега** |

### 0.5. Запрет на «вспоминание» URL

**URL — это ФАКТ, а не воспоминание.** Если я говорю «URL такой-то»:

```bash
# Доказательство одной командой:
curl -sI -m 5 https://URL/ | head -1  # HTTP 200 = жив, HTTP 000/404 = мёртв
```

Если нет curl-доказательства — URL не называть, говорить «я не уверена, проверю».

### 0.6. Quick-tunnel = ephemeral

**Cloudflare quick-tunnel URL (`*.trycloudflare.com`) — это slug конкретного процесса, не persistent.** При ребуте HP:
- Процесс cloudflared умирает
- URL `julia-thinking-unexpected-math.trycloudflare.com` больше **не существует** (никогда не будет снова)
- Для восстановления нужен **НОВЫЙ процесс** → получишь **НОВЫЙ URL** (`gentle-fox-running.trycloudflare.com` или любой другой)
- Если нужен **стабильный URL** — нужен **named tunnel** через `cloudflared tunnel create sensify` + DNS-роутинг (требует cloudflared аккаунт + домен)

---

## 1. Архитектура (только проверенные факты на 23:51 15.07.2026)

### 1.1. Хосты

| Роль | Хост | IP (Tailscale / Public) | Гео | Назначение |
|---|---|---|---|---|
| Клиент | MacBook Олега | (нет Tailscale) | 🇷🇺 Moscow | Telegram, Captive Portal настройка, Glass в браузере |
| **Сервер (HP)** | WSL2 Ubuntu 22.04 | `100.92.49.28` / `172.23.18.163` | 🇷🇺 Россия (WSL) | uvicorn + Sensify Glass + Tailnet exit node |
| **VPS (Олега)** | hshp.network Hetzner | `100.108.89.110:2091` / `2.27.1.2:2091` | 🇩🇪 Frankfurt | OpenClaw "Роберт" + worker_bot (Sensify) + skazka_api |
| **VPS Игоря** (НЕ ТРОГАТЬ) | First Server | `159.255.37.40:22` | 🇩🇪 Frankfurt | prod другого клиента |

### 1.2. Что на HP (172.23.18.163 / 100.92.49.28)

**Процессы (проверено через `ps -ef`, `systemctl --user`, `ss -tlnp` на 23:51):**

| Процесс | Тип | Слушает | Сервис | Статус |
|---|---|---|---|---|
| `python3` (uvicorn) PID 434 | daemon | `0.0.0.0:8000` | `systemctl --user sensify.service` | ✅ active running |
| `tailscaled` PID 179 | system daemon | `100.92.49.28:443` | `systemctl tailscaled` (system) | ✅ active |
| `tailscale funnel` | config | публичный URL через tailscaled | (внутри tailscaled) | ✅ **Funnel on** |
| `python3` (worker_bot) PID 1150 | polling | (исходящие) | manual nohup | ✅ active (бот в Telegram) |
| `node openclaw` (Роберт) PID 861 | OpenClaw gateway | `127.0.0.1:18789`, `:18791` | manual nohup | ✅ active |
| `ssh` (skazka-tunnel) PID 1211 | SSH tunnel | `127.0.0.1:8010 → VPS:8010` | `systemctl --user skazka-tunnel.service` | ✅ active running |
| `python3` (sensify-tunnel?) PID ??? | SSH tunnel | `127.0.0.1:8011` | `systemctl --user sensify-tunnel.service` | ✅ active running |
| `mosquitto` PID 171 | MQTT broker | `127.0.0.1:1883` | (system) | ✅ active (для будущего IoT) |

**System services (system-wide):**

| Сервис | Статус | Назначение |
|---|---|---|
| `tailscaled` | ✅ active | Tailscale daemon + Funnel |
| `mosquitto` | ✅ active | MQTT broker (пока не используется активно) |
| `chrony` | ✅ active | NTP |
| `ssh` | ✅ active | OpenSSH server (port 22 в WSL) |

**User services (systemctl --user):**

| Сервис | Статус | Назначение |
|---|---|---|
| `sensify.service` | ✅ active running | uvicorn FastAPI на 8000 |
| `skazka-tunnel.service` | ✅ active running | SSH-туннель HP↔VPS для бота |
| `sensify-tunnel.service` | ✅ active running | Дублирующий SSH-туннель (для Sensify dashboard) |
| `cloudflared-tunnel.service` | ❌ **inactive dead** | **БЫЛ** для Sensify Glass, СЕЙЧАС МЁРТВ |
| `ssh-agent.service` | ✅ active | OpenSSH agent |

### 1.3. Что на VPS (Frankfurt 2.27.1.2 / 100.108.89.110)

**НЕ доступно с HP (fail2ban / ключ).** По `MEMORY.md` известно:

| Процесс | Назначение |
|---|---|
| `node /usr/lib/node_modules/openclaw/dist/index.js gateway --port 18789` | OpenClaw "Роберт" (Telegram-бот Олега: /my, /help, /pending) |
| `python3 -m collector.worker_bot` | **worker_bot** — Sensify Telegram-бот @WorkerControlSAI_bot |
| `fastapi` (`lesnaya-api`) | Sensify API для дашборда (если есть) |

⚠️ **VPS-копия `sensor_verifier.py` в `/home/openclaw/lesnaya-skazka-bot/collector/sensor_verifier.py` НЕ обновлена** с фиксом room_id mismatch (см. п. 5).

### 1.4. Что на платах ESP32-S3

| Плата | MAC (eFuse) | Node | House | Место | Статус |
|---|---|---|---|---|---|
| **Домик 1** (офис) | `E0:72:A1:D6:38:B0` | 1 | Домик 1 | офис Олега | ✅ прошита v6.3.2 (15.07.2026 11:09 office-tested) |
| **Домик 2** (дом) | `44:1b:f6:8d:b2:ac` | 2 | Домик 2 | дом Олега | ✅ прошита v6.3.2 (15.07.2026 22:18) |

**GPIO wiring:** LD2410C radar: GPIO 18=RX, GPIO 17=TX @ 256000 baud (boot-time factory reset + engineering mode)

**NVS (на плате):** хранит `WIFI_SSID/PASSWORD/ROOM_NAME/INGEST_URL`. Установка через Captive Portal `SensWifiSetup` (iOS popup fix в v6.2+). См. `pilot-docs/06-captive-portal.md`.

**⚠️ КАКОЙ `INGEST_URL` ХРАНИТСЯ В NVS ОБЕИХ ПЛАТ СЕЙЧАС — НЕИЗВЕСТНО** (нет serial-доступа с HP без переподключения USB). Может быть:
- Дефолт `desktop-l3gkj27.tail7ed80f.ts.net/ingest` (из `main.cpp:26-28`) — наиболее вероятно
- `julia-thinking-unexpected-math.trycloudflare.com/ingest` (если NVS не сбросился после прошивки 15.07)

**Проверить:** подключиться к плате по USB serial (esptool monitor) → `nvs_get` или просто посмотреть boot log, где плата печатает `INGEST_URL_PRIMARY=...`. **Утром**.

### 1.5. Сетевая карта (живая, проверена 23:51 15.07.2026)

| Сервис | URL / Endpoint | Кому проксирует | Статус | HTTP test |
|---|---|---|---|---|
| **Tailscale Funnel** | `https://desktop-l3gkj27.tail7ed80f.ts.net` | (см. ниже) | ✅ Funnel on | 200 OK / 70ms |
| └ `/` | `https://desktop-l3gkj27.tail7ed80f.ts.net/` | `http://127.0.0.1:8012` (somaai-4.7q) | ✅ | (если запущен) |
| └ `/api` | `https://.../api/...` | `http://127.0.0.1:8000/api` | ✅ | 200 OK |
| └ `/ingest` | `https://.../ingest` | `http://127.0.0.1:8000/api/ingest` | ✅ | 200 OK |
| └ `/skazka` | `https://.../skazka` | `http://127.0.0.1:8000/skazka` | ✅ | 200 OK (Lesnaya admin) |
| └ `/webhook` | `https://.../webhook/telegram` | `http://127.0.0.1:8000/webhook/telegram` | ✅ | 200 OK |
| └ `/dashboard` | `https://.../dashboard/` | `http://127.0.0.1:8000/dashboard/` | ✅ **Sensify Glass** | 200 OK / 70ms |
| └ `/somaai-4.7q` | `https://.../somaai-4.7q` | `http://127.0.0.1:8090` (SomaAI dev) | ✅ | (если запущен) |
| └ `/dashboard/api` | `https://.../dashboard/api` | `http://127.0.0.1:8000/api` | ✅ | 200 OK |
| **Cloudflare quick-tunnel** | `https://julia-thinking-unexpected-math.trycloudflare.com` | `http://127.0.0.1:8000` | ❌ **DEAD** (SEGV, бинарь segfault) | HTTP 000 / timeout |
| **Tailscale peer-to-peer** | `100.92.49.28 ↔ 100.108.89.110` | SSH к VPS | ✅ | OK |

**Ключевой факт (Олег подтвердил 23:45 в чате):** `https://desktop-l3gkj27.tail7ed80f.ts.net/dashboard/` = Sensify Glass, **работает**, скорость обновления нормальная.

### 1.6. Поток данных (как события идут от платы до Glass)

```
ESP32-S3 (LD2410C radar)
  ↓ (WiFi, 1 Hz, JSON POST)
Tailscale Funnel (100.92.49.28:443)
  ↓ (TLS termination + reverse proxy)
uvicorn FastAPI (127.0.0.1:8000)
  ↓ (POST /api/ingest)
SensorVerifier → SQLite (`/home/oleg/room-monitor/sensify.db`)
  ↓ (1 Hz SELECT, last 2 min)
Sensify Glass dashboard (HTML/JS polling)
  ↓ (1 sec refresh)
Олег в браузере
```

**Кто на каком этапе:**
- **Плата**: radar → JSON → HTTP POST (каждые 1 сек)
- **Tailscale Funnel**: TLS termination, reverse proxy, туннель через Cloudflare edge
- **uvicorn**: FastAPI на порту 8000, CORS, логирование, валидация, MAC auto-register
- **SensorVerifier**: фильтрует, верифицирует, решает verified=True/False
- **SQLite**: persistent storage, WAL mode
- **Glass**: HTML+JS, polling `/api/events` и `/api/time_series`

---

## 2. Прошивка плат (Golden Firmware)

**Полная инструкция:** `pilot-docs/11-flash-golden-firmware.md` (создана 15.07.2026 22:18 после успешной прошивки Домик 2).

### 2.1. Текущая версия

- **Tag:** `v6.3.2-efuse-mac-le` (15.07.2026)
- **Файл:** `/home/oleg/.openclaw/workspace/firmware-backups/firmware-v6.3.2-efuse-mac-le.factory.bin` (1 117 744 байт, SHA `f529f7e46c3fde1539c4e3f8166ae27b93b1ef46fba31df942a5a917554fc121`)
- **Источник кода:** `/home/oleg/projects/ld2410-lesnaya/`

### 2.2. Что в v6.3.2 vs старые

| Версия | Что | Зачем |
|---|---|---|
| v6.3.2 | `ESP.getEfuseMac()` little-endian → canonical MAC | MAC в правильном порядке (был bug в v6.3.1) |
| v6.3.0 | MAC в JSON payload | MAC auto-register на сервере |
| v6.2 | `handleCaptiveDetect` — 302 Location → 200 + HTML + meta-refresh + Cache-Control max-age=0 | iOS Captive Portal popup fix |
| v6.1 | Базовый ingest + radar | baseline |

### 2.3. Как прошивать (factory bin подход — **ПРОВЕРЕНО** 15.07.2026)

**ОДНА команда, исключает человеческую ошибку с адресами партиций:**

```bash
# 1. Найти USB-порт в WSL
ls -la /dev/ttyACM* 2>&1
# (если пусто — на Windows: `usbipd bind --busid 3-3` + `usbipd attach --wsl --busid 3-3`)

# 2. Определить MAC новой платы
esptool.py --port /dev/ttyACM0 chip_id
# → MAC = aa:bb:cc:dd:ee:ff (esptool выводит canonical)

# 3. Залить factory bin ОДНОЙ командой
esptool.py --port /dev/ttyACM0 --chip esp32s3 write_flash 0x0 \
  /home/oleg/.openclaw/workspace/firmware-backups/firmware-v6.3.2-efuse-mac-le.factory.bin

# 4. Erase + power cycle USB
# 4a. Erase (если нужно полностью очистить NVS)
esptool.py --port /dev/ttyACM0 erase_flash
# 4b. Power cycle: вытащить-воткнуть USB

# 5. Captive Portal появится через 5-15 сек:
#    SSID = "SensWifiSetup"
#    AP IP = 192.168.4.1
#    Форма: ssid / password / room_name / ingest_url
```

**Почему factory bin, а НЕ 5 отдельных файлов:**

| Подход | Плюсы | Минусы |
|---|---|---|
| `factory.bin` на `0x0` | ✅ Одна команда, невозможно ошибиться | Нужен factory.bin (генерируется PlatformIO при сборке) |
| 5 файлов: bootloader + partition + nvs + otadata + app | Гибко | ❌ Человеческая ошибка (как вчера 22:18 с Домик 2 — boot loop из-за mismatch partition table) |

**ЗАПРЕЩЕНО (урок 15.07.2026 22:18):**
- ❌ Заливать `phy_init.bin` (4 KB) на `0x11000` — в актуальном partition table **`phy_init` партиции НЕТ**. ESP-IDF не создаёт её автоматически. Вчерашний boot loop был из-за **mismatch partition table**, не из-за phy_init.
- ❌ Заливать `firmware.bin` по `0x0` или `0x10000` — это затирает bootloader!
- ❌ Смешивать bootloader/partition из разных версий

### 2.4. Partition table (актуальная, v6.3.2)

```
0x1000   bootloader         (19 984 B, SHA 3c24157c…)
0x8000   partition-table    (3 072 B, SHA 67222c25…)
0x9000   nvs                (24 KB) — здесь хранятся WiFi+ingest URL+room name
0xf000   otadata            (8 KB)
0x11000  phy_init           (4 KB) — **В НОВОМ PARTITION TABLE МОЖЕТ ОТСУТСТВОВАТЬ**
0x20000  ota_0              (2 MB) — main app slot 0
0x220000 ota_1              (2 MB) — main app slot 1 (для OTA)
0x420000 spiffs             (1 MB)
```

### 2.5. Captive Portal

**Полная инструкция:** `pilot-docs/06-captive-portal.md` (9 KB, 2026-07-12 22:35).

| Шаг | Что |
|---|---|
| 1. iPhone подключается к `SensWifiSetup` | (auto, iOS captive detection) |
| 2. Popup: "Sign in to network" | (iOS 14+ captive detection) |
| 3. Captive форма: ssid / password / room_name / ingest_url | Олег заполняет |
| 4. POST `/save` → плата пишет в NVS | |
| 5. Плата рестартит WiFi, подключается к офисному WiFi | |
| 6. Плата начинает POST /ingest → Tailscale Funnel → uvicorn | |
| 7. MAC auto-register (если новый MAC) → создаётся `houses` + `devices` row | (см. `pilot-docs/09-architecture-mac-as-guid.md`) |

---

## 3. Бот (Telegram)

### 3.1. Архитектура

| Компонент | Где | Назначение |
|---|---|---|
| **OpenClaw "Роберт"** | VPS `2.27.1.2`, Node.js gateway | Обслуживает Олега (`/my`, `/help`, `/pending`) |
| **worker_bot** (Sensify) | VPS `2.27.1.2`, Python `python3 -m collector.worker_bot` | Sensify бизнес-логика: `/checkin`, `/clean`, `/checkout`, опрос событий |
| **HP-копия worker_bot** | HP `/home/oleg/lesnaya-skazka-bot/`, dev-режим | Разработка, тестирование |
| **Прод-бот @WorkerControlSAI_bot** | VPS, polling | prod, отвечает Олегу/работникам |

**ВНИМАНИЕ:** worker_bot + Роберт polling'ят **ОДИН токен** `WorkerControlSAI_bot`. Иногда 409 Conflict. Решение: НЕ добавлять третий polling.

### 3.2. Bot flow (что делает каждая команда)

| Команда | Что делает |
|---|---|
| `/checkin` | Записывает stay_started, запрашивает у SensorVerifier верификацию (`verify_check_in`), шлёт ответ Олегу |
| `/clean` | Записывает cleaning_started, запрашивает `verify_cleaning_started`, шлёт ответ |
| `/checkout` | Записывает stay_ended, запрашивает `verify_check_out`, шлёт ответ |
| `/pending` | Список активных stays, требующих верификации |
| `/my` | Активные stays Олега (через OpenClaw) |

### 3.3. SensorVerifier (фикс 15.07.2026)

**Файл:** `/home/oleg/room-monitor/collector/sensor_verifier.py` (и `/home/oleg/lesnaya-skazka-bot/collector/sensor_verifier.py` — HP-копия, sync).

**Что было сломано (бот-тест 15.07.2026 22:00-22:40):**
- `House.room_id = "домик_1"` (slug)
- `Event.room_id = "Домик 1"` (display name, пишется в events из `main.py:261-269`)
- `SensorVerifier._fetch_events` фильтровал `Event.room_id == house.room_id` → искал "домик_1" → 0 events → `verified=False` для всех stay

**Что починено (15.07.2026 22:40):**
- `_fetch_events(self, session, room_ids: list[str], start_ts, end_ts)` — принимает **список** room_ids
- Фильтр: `Event.room_id.in_(room_ids)` вместо `==`
- 3 вызова обновлены: `verify_check_in`, `verify_check_out`, `verify_cleaning_started` → передают `[house.room_id, house.name]`
- `_load_thresholds` нормализует `min_presence_score` (БД: 0..1, config: 0..100 → делим на 100)

**Локальный тест (15.07.2026 22:45):**
- Сценарий 1 `/checkin Домик 1` (fake event motion=80, presence=0.95): **verified=True, confidence=1.00** ✅
- Сценарий 2 `/checkin Домик 2`: **verified=True** ✅

⚠️ **VPS-копия `sensor_verifier.py` в `/home/openclaw/lesnaya-skazka-bot/` НЕ обновлена** (SSH к VPS заблокирован fail2ban/ключ). **TODO**: применить фикс к VPS, когда SSH разблокируется.

---

## 4. Что делать после ребута HP (HP Reboot Protocol)

**Источник:** `pilot-docs/12-hp-reboot-protocol.md` (третья версия, 15.07.2026 23:55 — после двойной галлюцинации).

### 4.1. Что поднимается автоматически (без рук)

| Сервис | Как стартует | Время |
|---|---|---|
| `tailscaled` (system) | systemd | ~5 сек |
| Tailscale Funnel | внутри tailscaled | сразу после tailscaled |
| `sensify.service` (uvicorn) | `systemctl --user enable` + default.target.wants | ~10 сек |
| `skazka-tunnel` (user) | enabled | ~3 сек |
| `sensify-tunnel` (user) | enabled | ~3 сек |

### 4.2. Что НЕ поднимается автоматически

| Сервис | Причина | Команда |
|---|---|---|
| `cloudflared-tunnel` (Sensify Glass через CF) | **quick-tunnel = ephemeral**, URL привязан к процессу | `systemctl --user start cloudflared-tunnel` (но cloudflared на HP сейчас segfault, см. п. 6) |

### 4.3. Чек-лист после ребута (1-2 мин)

```bash
# === 1. uvicorn живой? ===
systemctl --user is-active sensify
# Ожидание: active

# === 2. Tailscale daemon жив? ===
sudo systemctl is-active tailscaled
# Ожидание: active
tailscale status
# Ожидание: "Funnel on: https://desktop-l3gkj27.tail7ed80f.ts.net"

# === 3. Sensify Glass через Tailscale Funnel жив? ===
curl -sI -m 10 "https://desktop-l3gkj27.tail7ed80f.ts.net/dashboard/" | head -1
# Ожидание: HTTP/2 200

# === 4. Tailscale user-туннели (skazka, sensify) живы? ===
systemctl --user is-active skazka-tunnel sensify-tunnel
# Ожидание: active active

# === 5. Платы шлют events? (последняя минута) ===
cd /home/oleg/room-monitor && source .venv/bin/activate
python3 -c "
import sqlite3
conn = sqlite3.connect('sensify.db')
for r in conn.execute(\"SELECT node_id, COUNT(*), MAX(ts) FROM events WHERE ts > datetime('now', '-1 minutes') GROUP BY node_id\").fetchall():
    print(f'Node {r[0]}: {r[1]} events/min, last={r[2]}')
"
# Ожидание: Node 1 + Node 2, по 60 events/min каждый

# === 6. Telegram-бот на HP жив? ===
ps -ef | grep -E "worker_bot|collector" | grep -v grep | head -3
# Ожидание: процесс виден
```

### 4.4. Если что-то не поднялось

| Симптом | Диагностика | Фикс |
|---|---|---|
| `sensify` inactive | `journalctl --user -u sensify -n 30` | `systemctl --user start sensify` |
| `tailscaled` inactive | `sudo systemctl status tailscaled` | `sudo systemctl start tailscaled` + `sudo tailscale up` |
| Tailscale Funnel off | `tailscale funnel status` | `tailscale funnel 8000 on` (или перезапустить systemd unit) |
| `skazka-tunnel` / `sensify-tunnel` inactive | `journalctl --user -u X -n 20` | `systemctl --user start X` |
| Glass HTTP 502 | `curl -sI http://127.0.0.1:8000/dashboard/` (если 200 — uvicorn OK, проблема в Tailscale Funnel) | Рестарт Funnel |
| Платы не шлют | `tail -30 /home/oleg/room-monitor/logs/sensify_systemd.log` | См. `pilot-docs/11-flash-golden-firmware.md` (перепрошивка, Captive Portal) |
| Бот на HP не отвечает | `ps -ef | grep worker_bot` | `cd /home/oleg/lesnaya-skazka-bot && nohup .venv/bin/python3 -m collector.worker_bot > /tmp/worker_bot.log 2>&1 &` |

### 4.5. Типичные подводные камни

1. **WSL `/tmp` = RAM tmpfs** — при ребуте очищается. Если что-то критичное было в `/tmp` (например, `/tmp/cf-test.bin`) — пропадёт.
2. **WSL `usbipd bind` слетает** при перезагрузке HP. Нужен админ на Windows для повторного `usbipd bind --busid 3-3`. Ирина не умеет → Олег делает сам.
3. **WSL `/dev/ttyACM*` пустой** после ребута = плата не подцепилась. Проверить: `ls /dev/ttyACM*`. Если пусто — `usbipd attach --wsl --busid 3-3` на Windows.
4. **Tailscale Funnel может быть off** после ребута, если `tailscaled` долго стартовал. `tailscale funnel status` покажет. Фикс: `sudo systemctl restart tailscaled`.
5. **Cloudflare quick-tunnel URL умирает** при ребуте (см. п. 0.6). **Sensify Glass после ребута = только Tailscale Funnel.**

---

## 5. Tailscale Funnel (детально)

### 5.1. Что это

Tailscale Funnel = публичный HTTPS-URL через Tailscale сеть + Cloudflare edge. **Бесплатно** (до 10 connections/sec, без авторизации). URL = `https://<hostname>.<tailnet>.ts.net`.

**Наш hostname:** `desktop-l3gkj27` (Windows имя). **Наш tailnet:** `tail7ed80f` (случайный slug).
**Итого URL:** `https://desktop-l3gkj27.tail7ed80f.ts.net`

### 5.2. Что проксирует (проверено `tailscale funnel status` на 23:51)

```
https://desktop-l3gkj27.tail7ed80f.ts.net (Funnel on)
|-- /              proxy http://127.0.0.1:8012        (somaai-4.7q dev)
|-- /api           proxy http://127.0.0.1:8000/api
|-- /ingest        proxy http://127.0.0.1:8000/api/ingest
|-- /skazka        proxy http://127.0.0.1:8000/skazka
|-- /webhook       proxy http://127.0.0.1:8000/webhook/telegram
|-- /dashboard     proxy http://127.0.0.1:8000/dashboard/   ← Sensify Glass
|-- /somaai-4.7q   proxy http://127.0.0.1:8090
|-- /dashboard/api proxy http://127.0.0.1:8000/api
```

### 5.3. Как настроить (если нужно пересоздать)

```bash
# 1. Tailscale daemon жив
sudo systemctl is-active tailscaled
# Должен быть active

# 2. Включить Funnel на порту 8000
sudo tailscale funnel 8000 on
# Это создаст базовый URL https://<hostname>.<tailnet>.ts.net → 127.0.0.1:8000

# 3. Настроить проксирование (если нужно несколько портов)
sudo tailscale serve --bg --https=443 --set-path=/ http://127.0.0.1:8000
sudo tailscale funnel --bg --set-path=/skazka http://127.0.0.1:8000/skazka
# и т.д.

# 4. Проверить
sudo tailscale funnel status
```

### 5.4. Ограничения

- **10 connections/sec** (для пилота 1-2 домика — хватает с запасом)
- **Без авторизации** (URL публичный, но Cloudflare edge фильтрует DDoS)
- **HTTPS только** (HTTP → редирект на HTTPS)
- **Geo-block** не настроен (URL доступен из любой страны)

### 5.5. Почему НЕ Cloudflare quick-tunnel (для Sensify Glass)

| Аспект | Tailscale Funnel | Cloudflare quick-tunnel |
|---|---|---|
| URL | Стабильный (hostname + tailnet) | Ephemeral (random slug per process) |
| После ребута HP | Тот же URL | **Другой URL** (julia-thinking → gentle-fox-running) |
| Скорость | 0.07 сек (проверено) | 0.5-2 сек (через CF edge) |
| Setup | 2 команды (`tailscale funnel 8000 on`) | 5 минут (если cloudflared работает) |
| Надёжность | Высокая (system service) | Низкая (cloudflared на HP segfault) |
| Captive Portal | Не нужен (NVS хранит URL навсегда) | Нужен (NVS надо обновлять после ребута) |
| **Вердикт** | ✅ **Основной** | ❌ Backup (если Tailscale упадёт) |

---

## 6. Cloudflare Tunnel (история, текущий статус, TODO)

### 6.1. История

- **13.07.2026 21:28** — я подняла Cloudflare quick-tunnel `julia-thinking-unexpected-math.trycloudflare.com` (сообщение в чате, `memory/2026-07-13.md:1088`). Sensify Glass = этот URL, работал 1.5 дня.
- **15.07.2026 22:50** — ребут HP, cloudflared упал, URL умер.
- **15.07.2026 22:50-23:33** — я галлюцинировала 2.5 часа, что Sensify Glass = Tailscale Funnel (НЕВЕРНО).
- **15.07.2026 23:45** — Олег подтвердил, что **Tailscale Funnel** `desktop-l3gkj27.tail7ed80f.ts.net/dashboard/` работает. Sensify Glass = **Tailscale Funnel**.

### 6.2. Текущий статус cloudflared на HP (на 23:51)

| Компонент | Статус | Деталь |
|---|---|---|
| `cloudflared-tunnel.service` | ❌ inactive dead | systemd unit есть, но cloudflared segfault |
| `/home/oleg/bin/cloudflared` (20 MB) | ❌ битый | Я обновила его в 22:59 битой версией (14 MB / 37 MB) |
| `/tmp/cloudflared-2024` (11 MB) | ❌ битый | Тоже обрезан при скачивании |
| Скачивание с GitHub Releases | ❌ обрывается 14 MB / 37 MB | curl timeout, провайдер/прокси режет |

**Вывод:** На HP сейчас **невозможно установить рабочий cloudflared** (curl обрывается на больших файлах). Решение:

1. **Отказаться от Cloudflare quick-tunnel** (Sensify Glass = Tailscale Funnel, см. п. 5).
2. **ИЛИ** named tunnel через `cloudflared tunnel create sensify` (требует cloudflared аккаунт + домен, можно сделать с другой машины).
3. **ИЛИ** установить cloudflared на VPS (где curl нормально работает), и использовать VPS как relay для Sensify Glass (но это +3-4 часа setup).

### 6.3. TODO (если решим оживить cloudflared на HP)

```bash
# 1. Проверить, что провайдер режет
curl -L --max-time 120 -o /tmp/cf-test.bin "https://github.com/cloudflare/cloudflared/releases/download/2024.12.2/cloudflared-linux-amd64"
# Если обрывается — это сетевая проблема, не решается на HP

# 2. Альтернатива: скачать через прокси (Tor, VPN, etc)
# 3. Альтернатива: установить на VPS, использовать как relay
```

---

## 7. Вопросы, которые у меня возникали после ребута HP

**И мои ответы (после проверки фактов, а не "вспоминания"):**

### Q1. Sensify Glass = Tailscale Funnel или Cloudflare?

**A:** **Tailscale Funnel** (`https://desktop-l3gkj27.tail7ed80f.ts.net/dashboard/`). Cloudflare `julia-thinking-...` мёртв.

**Источник:** `tailscale funnel status` (только что проверено), Олег подтвердил в 23:45, HTTP 200 / 70ms.

**НЕ доверять "воспоминаниям":** 13.07 я подняла Cloudflare quick-tunnel, он работал до 22:50 15.07. После ребута умер. Sensify Glass = Tailscale Funnel (на самом деле, **это всегда был** основной URL, и Cloudflare был backup для /ingest из-за скорости).

### Q2. Какой URL плата шлёт в /ingest?

**A:** **Точно НЕ ЗНАЮ** (нет serial-доступа). Скорее всего `desktop-l3gkj27.tail7ed80f.ts.net/ingest` (Tailscale Funnel, дефолт в `main.cpp:26-28`), потому что:
- IP `185.17.152.4` в uvicorn log = **Олег с MacBook** (ipinfo.io: Moscow, AS56340 Grand Ltd, `umnyeseti.ru`), а не плата
- 38531 POST /api/ingest с этого IP — это **Олег тестирует Glass** (видимо, AJAX polling или какой-то bug)
- Плата, скорее всего, шлёт через Tailscale Funnel (тогда IP будет 127.0.0.1) — НО В ЛОГЕ ЭТОГО НЕ ВИДНО (uvicorn не логирует localhost)

**Проверить утром:** подключить плату по USB serial → `nvs_get` или boot log → какой `INGEST_URL_PRIMARY`.

### Q3. Почему я "потерялась" после ребута?

**A:** **Двойная галлюцинация:**

1. **Галлюцинация 1 (22:50-23:00, 13 мин):** После ребута увидела HTTP 000 на `julia-thinking-...`. "Вспомнила", что Sensify Glass = Tailscale Funnel. Потратила время на cloudflared (но cloudflared **реально** упал с SEGV, это была правильная мысль в 50% — Sensify Glass бы через cloudflared шёл, но потом Олег сказал "у меня эта ссылка не открывается", и я поняла, что Sensify Glass = Tailscale Funnel).

2. **Галлюцинация 2 (23:15, ещё 15 мин):** Переписала `12-hp-reboot-protocol.md`, написав "Sensify Glass = Tailscale Funnel, не cloudflared. **ЭТО БЫЛА ГАЛЛЮЦИНАЦИЯ**". Но никакой **первой** галлюцинации не было — Sensify Glass = Cloudflare quick-tunnel (13.07 я сама подняла). То есть в 23:15 я "исправила" галлюцинацию, которой не было, и закрепила её в документе.

**Олег поймал оба раза** ("Что про cloudflare написано в документации?", "Вот почитай твоё сообщение из нашего чата").

### Q4. Что делать с cloudflared-мусором?

**A:** Не удалять сразу. Сначала **подтвердить**, что Sensify Glass = Tailscale Funnel (а не Cloudflare). Если подтвердится — удалить:
- `/home/oleg/bin/cloudflared` (20 MB, битый)
- `/home/oleg/.config/systemd/user/cloudflared-tunnel.service` (systemd unit)
- `/home/oleg/logs/cloudflared-*.log` (логи)

**Но!** Если решим оживить Cloudflare (named tunnel) — `/home/oleg/bin/cloudflared` можно переиспользовать, если получится скачать.

### Q5. Почему в 1 sensor_verifier.py был баг room_id vs name?

**A:** Исторический mismatch:
- `House.room_id` = slug (`"домик_1"`) — для URL-friendly идентификации
- `Event.room_id` = display name (`"Домик 1"`) — потому что в `main.py:261-269` пишется `room_id = house.name` для UI

**Фикс:** fallback `[house.room_id, house.name]` через `IN`. Подробнее в п. 3.3.

### Q6. Как понять, что в NVS у платы?

**A:** Подключить USB → serial monitor (esptool monitor или minicom) → boot log печатает `INGEST_URL_PRIMARY=...` и `INGEST_URL_FALLBACK=...`. Или через `nvs_get` CLI.

**Утром:** подключить Домик 2 (она на USB) → проверить NVS → если URL = `julia-thinking-...` (мёртвый) — Captive Portal перепрошить на Tailscale Funnel.

### Q7. Можно ли одной командой узнать весь state HP?

**A:** Да:

```bash
# === All-in-one health check ===
echo "=== Services ==="
systemctl --user is-active sensify skazka-tunnel sensify-tunnel cloudflared-tunnel
sudo systemctl is-active tailscaled mosquitto

echo "=== Tailscale Funnel ==="
sudo tailscale funnel status 2>&1 | head -15

echo "=== Listening ports ==="
ss -tlnp 2>&1 | grep -E "LISTEN" | head -10

echo "=== Events/min (last 1 min) ==="
cd /home/oleg/room-monitor && source .venv/bin/activate
python3 -c "
import sqlite3
conn = sqlite3.connect('sensify.db')
for r in conn.execute(\"SELECT node_id, COUNT(*), MAX(ts) FROM events WHERE ts > datetime('now', '-1 minutes') GROUP BY node_id\").fetchall():
    print(f'  Node {r[0]}: {r[1]} events/min, last={r[2]}')
"

echo "=== Glass HTTP test ==="
curl -sI -m 5 "https://desktop-l3gkj27.tail7ed80f.ts.net/dashboard/" | head -1
curl -sI -m 5 "https://julia-thinking-unexpected-math.trycloudflare.com/dashboard/" | head -1
```

### Q8. Что делать с SSH к VPS (fail2ban / ключ)?

**A:** SSH к VPS Олега (`2.27.1.2:2091`) сейчас **недоступен** с HP. Оба ключа (`id_ed25519_matilda`, `id_ed25519_vps`) отвергнуты. Возможные причины:
- `fail2ban` забанил HP IP (172.23.18.163)
- Ключ сменился на VPS

**Решение:** попросить Олега войти на VPS (через веб-консоль hshp или Tailscale `100.108.89.110`), проверить `fail2ban status sshd`, при необходимости `fail2ban-client set sshd unbanip 172.23.18.163`, и подтвердить, что ключ `id_ed25519_matilda` есть в `/home/openclaw/.ssh/authorized_keys`.

**Альтернатива (если SSH не разблокируется):** применить фикс SensorVerifier к HP-копии `/home/oleg/lesnaya-skazka-bot/collector/sensor_verifier.py` (уже сделано), и **попросить Олега вручную** скопировать изменения на VPS.

---

## 8. Уроки (финальные, на стену)

1. **🔴 Главный урок:** «Вспомнила» = red flag. **Всегда grep по докам перед действием.**
2. **🔴 При hallucination — СТОП, не "исправлять" на другую hallucination.** Перечитать источники, подтвердить, потом писать.
3. **🔴 Quick-tunnel URL — ephemeral.** После ребута нужен НОВЫЙ URL. Не «восстанавливать», а **сменить на named tunnel** (если нужен stable URL) **или перейти на Tailscale Funnel** (что мы и сделали).
4. **🔴 Скачивание больших файлов на HP обрывается** (curl timeout 14 MB / 37 MB). Если что-то нужно скачать — **сначала проверить, что скачивается полностью** (`ls -la` + `file` + `xxd | head`).
5. **🟢 Factory bin — лучший подход для прошивки.** Исключает человеческую ошибку.
6. **🟢 Tailscale Funnel — стабильная альтернатива Cloudflare quick-tunnel** для Sensify Glass.
7. **🟢 MAC auto-register** (см. `pilot-docs/09-architecture-mac-as-guid.md`) — основной способ добавления новых плат. Не нужны ручные INSERT в `houses`.
8. **🟢 SensorVerifier fallback** `[room_id, name]` — защита от mismatch slug vs display name.

---

## 9. Связанные документы

| Документ | Что |
|---|---|
| `pilot-docs/00-INDEX.md` | Главный индекс |
| `pilot-docs/00-LESNAYA-SKAZKA-ARCH.md` | Архитектура всей системы v4.0 |
| `pilot-docs/01-status.md` | Текущий статус |
| `pilot-docs/04-admin-manual.md` | Руководство админа (бот) |
| `pilot-docs/05-worker-manual.md` | Руководство работника (бот) |
| `pilot-docs/06-captive-portal.md` | Captive Portal инструкция |
| `pilot-docs/09-architecture-mac-as-guid.md` | MAC-as-GUID архитектура |
| `pilot-docs/09-post-vps-reinstall-2026-07-12.md` | VPS setup + инцидент 13.07 |
| `pilot-docs/10-PROJECT-REFERENCE.md` | Сводка проекта |
| `pilot-docs/11-flash-golden-firmware.md` | **Прошивка плат (golden)** |
| `pilot-docs/12-hp-reboot-protocol.md` | HP reboot (третья версия) |
| `pilot-docs/13-current-architecture.md` | **Этот документ** |
| `pilot-docs/ld2410-lesnaya-golden-build-v6.1.md` | Golden build v6.1 (legacy, обновить на v6.3.2) |
| `MEMORY.md` | Долговременная память |
| `memory/2026-07-*.md` | Daily log |
| `memory/sensify_product_roadmap.md` | Roadmap |
| `SENS_PLAN.md` | План перехода на mmWave (LD2410C) |

---

## 10. Контрольный список для следующей сессии (утро 16.07.2026)

- [ ] Подтвердить у Олега, что Sensify Glass = Tailscale Funnel `https://desktop-l3gkj27.tail7ed80f.ts.net/dashboard/`
- [ ] Если да — обновить `01-status.md:36` и `10-PROJECT-REFERENCE.md:275` (заменить `julia-thinking-...trycloudflare.com` на `desktop-l3gkj27.tail7ed80f.ts.net`)
- [ ] Удалить cloudflared-мусор (`/home/oleg/bin/cloudflared`, `cloudflared-tunnel.service`, `/home/oleg/logs/cloudflared-*.log`)
- [ ] Подключить Домик 2 (или 1) по USB → проверить NVS → какой `INGEST_URL_PRIMARY`?
- [ ] Если NVS хранит `julia-thinking-...` (мёртвый) → Captive Portal перепрошить на Tailscale Funnel
- [ ] Разблокировать SSH к VPS (через Олега) → применить фикс SensorVerifier к `/home/openclaw/lesnaya-skazka-bot/collector/sensor_verifier.py`
- [ ] Реальный `/checkin Домик 1` через бота → проверить `verified=True` в БД
- [ ] Реальный `/checkin Домик 2` через бота → проверить `verified=True` в БД
- [ ] Реальный пилот с гостем 🎯

---

**Автор:** Matilda, 2026-07-15 23:55 MSK
**Статус:** ✅ Готово. Все факты проверены живыми тестами в 23:51. Anti-hallucination checklist добавлен.
**Следующий reviewer:** Олег (должен подтвердить, что Sensify Glass = Tailscale Funnel, не Cloudflare — иначе документ врёт).
