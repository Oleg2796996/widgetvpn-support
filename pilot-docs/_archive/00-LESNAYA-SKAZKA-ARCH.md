> # ⚠️ SUPERSEDED — НЕ ИСПОЛЬЗОВАТЬ КАК ИСТОЧНИК ПРАВДЫ ⚠️
>
> Этот файл заменён новой структурой `/pilot-docs/00-11`.
> См. **[`_archive/README.md`](./README.md)** для маппинга legacy → новые доки.
>
> Возможно, тут есть **ошибки и устаревшая информация**. Всегда проверяй в актуальных доках.
>
> ---

# Лесная сказка — Архитектура и особенности реализации

> **Версия:** v4.0 (Captive Portal + Sensify Glass + v6.1 firmware)
> **Назначение:** документация для разработчиков и ИИ-агентов, чтобы не гадать каждый раз
> **Дата последнего обновления:** 2026-07-12 15:50 MSK
> **Автор сессии:** Олег Коновалов (tg:338690918, worker_id=2, is_admin=1) + OpenClaw
> **Каноническая копия:** `/home/oleg/.openclaw/workspace/pilot-docs/00-LESNAYA-SKAZKA-ARCH.md`

---

## 0. Что нового в v4.0 (по сравнению с v3.4)

| Фича | Описание | Файлы |
|---|---|---|
| **ESP32 firmware v6.1.0-captive-portal** | Плата сама поднимает AP `SensWifiSetup`, Игорь настраивает Wi-Fi с телефона | `/home/oleg/projects/ld2410-lesnaya/` |
| **Golden Build зафиксирован** | Тег `v6.1.0-captive-portal`, SHA-256, rollback SOP | `pilot-docs/ld2410-lesnaya-golden-build-v6.1.md` |
| **Sensify Glass dashboard** | Страница `/dashboard/` показывает presence, distance, confidence (energy) | `/home/oleg/room-monitor/dashboard/` |
| **Confidence = max energy** | Отказ от `detection_resolution_cm` как источника confidence | `dashboard_api.py` |
| **Unified docs location** | Все актуальные доки перенесены в `/home/oleg/.openclaw/workspace/pilot-docs/` | `pilot-docs/00-INDEX.md` |
| **Backup firmware .bin** | v5 и v6.1 сохранены в workspace + project | `firmware-backups/` |

---

## 1. Общая архитектура

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Telegram      │     │   HP API        │     │  VPS (Frankfurt)│
│ @WorkerControlSAI│◄────┤  Sensify API    │     │ skazka_api:8010 │
│   worker_bot.py │     │  uvicorn:8000   │     │  worker_bot.py  │
│                 │     │                 │     │                 │
│ Команды:        │     │ Датчики:        │     │ БД: sensify.db  │
│ /start          │     │ LD2410C #0, #1  │     │ workers/houses  │
│ /checkin        │     │ events → SQLite │     │ sessions/tasks  │
│ /checkout       │     │ /api/time_series│     │                 │
│ /clean          │     │ /api/events     │     │                 │
│ /my             │     │ /api/dashboard/ │     │                 │
│ /admin_houses   │     │                 │     │                 │
│ /pending        │     │                 │     │                 │
└─────────────────┘     └────────┬────────┘     └─────────────────┘
        │                        │
        │      Tailscale Funnel  │
        └────────────────────────┘
                 https://desktop-l3gkj27.tail7ed80f.ts.net
                           │
              ┌────────────▼────────────┐
              │   ESP32-S3 + LD2410C      │
              │   v6.1.0-captive-portal   │
              │   Wi-Fi via Captive Portal│
              └───────────────────────────┘
```

**Домены:**
- **HP (DESKTOP-L3GKJ27)** — Windows + WSL, датчики, Sensify API (`:8000`), `sensors_config.json`, исходники бота
- **VPS (2.27.1.2:2091)** — Frankfurt, prod бот @WorkerControlSAI_bot, skazka_api, БД `sensify.db`
- **ESP32-S3** — прошивка `ld2410-lesnaya`, шлёт events через любой Wi-Fi

**Публичные URL:**
- **Tailscale Funnel:** `https://desktop-l3gkj27.tail7ed80f.ts.net/`
- **Sensify Glass:** `https://desktop-l3gkj27.tail7ed80f.ts.net/dashboard/?room=Домик%201`
- **Ingest URL (default для Captive Portal):** `https://desktop-l3gkj27.tail7ed80f.ts.net/ingest`

---

## 2. ESP32 firmware — Golden Build v6.1.0-captive-portal

### 2.1 Репозиторий и теги

| Параметр | Значение |
|---|---|
| **Canonical repo** | `/home/oleg/projects/ld2410-lesnaya` |
| **Current tag** | `v6.1.0-captive-portal` |
| **Current commit** | `8ebecf5c133b021142620674881f8653d1da3cc7` |
| **Firmware .bin SHA-256** | `bb03cef88313eec1a60a85200592ea9ab51f78cf480bbdbd38012b917b409ddc` |
| **Backup .bin** | `/home/oleg/.openclaw/workspace/firmware-backups/firmware-v6-captive-portal.bin` |
| **Golden Build doc** | `pilot-docs/ld2410-lesnaya-golden-build-v6.1.md` |

### 2.2 Подключение LD2410C

| Signal | ESP32-S3 GPIO | LD2410C |
|---|---|---|
| RX | **GPIO 18** | TX |
| TX | **GPIO 17** | RX |
| VCC | **3.3V** | VCC (НЕ 5V — нестабильно) |
| GND | GND | GND |

- Baud: **256000**
- Плата сама пробует разные пины/скорости, fallback — UART2 RX=18, TX=17 @ 256000

### 2.3 Captive Portal flow (v6.1)

1. Плата включается → если NVS пуст → поднимает AP `SensWifiSetup` (открытая)
2. Телефон подключается к `SensWifiSetup`
3. Автооткрывается форма (captive detection) или вручную `http://192.168.4.1/`
4. Форма: SSID, пароль Wi-Fi, **Название домика**, ingest URL
5. Save → плата перезагружается → STA WiFi → events → Glass

### 2.4 Что шлёт в ingest

- `presence`, `distance_m` (метры)
- `motion_energy`, `static_energy` (раньше `still_energy` — бэкенд отбрасывал)
- `motion_distance_m`, `static_distance_m`
- `detection_resolution_cm=75`
- `gates_motion[9]`, `gates_static[9]`
- Если `presence=false` → `distance: null`

### 2.5 Rollback

```bash
# На v5.0.0-prod (без Captive Portal)
cd /home/oleg/projects/ld2410-lesnaya
git checkout v5.0.0-prod
/home/oleg/.local/bin/pio run -t upload

# Или из .bin без пересборки:
esptool.py --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x0 /home/oleg/.openclaw/workspace/firmware-backups/firmware-v5.bin
```

---

## 3. Файлы и их роли

### VPS (`/home/openclaw/lesnaya-skazka-bot/collector/`)

| Файл | Назначение |
|---|---|
| `worker_bot.py` | Telegram-бот (aiogram 3.x), команды, polling, FSM, inline-кнопки |
| `skazka_api.py` | FastAPI на :8010, `/api/today`, `/api/tasks/open`, `/api/events/recent` |
| `cleaning_models.py` | SQLAlchemy ORM: Owner, Worker, House, GuestStay, CleaningSession, EventVerification, CleaningTask |
| `database.py` | `SessionLocal` для sensify.db, `Event` engine для sensify_hp.db (HP-зеркало) |
| `cleaning_service.py` | Бизнес-логика: record_check_in/out, record_cleaning_start/end, set_house_status |
| `sensor_verifier.py` | `SensorVerifier`: verify_check_in/out, verify_cleaning_started |
| `activity_engine.py` | `ActivityEngine.compute`: resample → buckets → verified_min, payout |
| `presence_filter.py` | `get_node_profile`, `sensors_config.json` loader с кешем |
| `events_proxy.py` | HTTP-обёртка для событий с HP через туннель :8500 |
| `sensors_config.json` | Калибровка v4 (30/30/30, nodes 0/1) |

### HP (`/home/oleg/room-monitor/collector/`)

| Файл | Назначение |
|---|---|
| `main.py` | FastAPI на :8000, `/api/time_series`, `/api/events`, `/api/health`, `/api/dashboard/*` |
| `dashboard_api.py` | Sensify Glass endpoints: `/api/dashboard/rooms`, `/summary`, `/timeseries` |
| `database.py` | SQLite + phantom filter в `get_latest_per_room()` и `get_events()` |
| `sensors_config.json` | Калибровка v2 (30/30/30, nodes 0/1) — первоисточник |
| `sensify.db` | Локальные events от LD2410C |

### ESP32 (`/home/oleg/projects/ld2410-lesnaya/`)

| Файл | Назначение |
|---|---|
| `src/main.cpp` | Setup, WiFi, sensor loop, HTTPS POST |
| `src/captive.cpp` | WebServer + DNSServer + Preferences (Captive Portal) |
| `src/captive.h` | API + struct CaptiveCreds |
| `platformio.ini` | ESP32-S3, espressif32@7.0.1, `ARDUINO_USB_CDC_ON_BOOT=1` |
| `README.md` | Краткое описание v5 + v6 |

---

## 4. State Machine для домиков

### 4.1 Поля `House`

```sql
manual_status VARCHAR(16)  -- 'free' | 'busy' | NULL
manual_status_at DATETIME
manual_status_reason VARCHAR(512)
manual_status_set_by INTEGER  -- worker_id
```

### 4.2 Переходы

```
[НЕТ stay]      [active/pending]  [pending_check]   [manually_closed]
   free     ───►      busy         ───►    pending  ───►  free (с payout 0)
     ▲                     │                  │
     │                     ▼                  │
     └────────── admin /admin_houses ─────────┘
```

### 4.3 Блокировки в `record_check_in`

```python
if house.manual_status == "busy":
    raise ValueError("Домик занят админом")
if house.manual_status != "free":
    blocking = s.query(GuestStay).filter(
        GuestStay.house_id == house_id,
        GuestStay.status.in_(["active", "pending_check"]),
    ).first()
    if blocking:
        raise ValueError(f"Нельзя заселить: stay #{blocking.id} в статусе {blocking.status}")
```

### 4.4 Блокировки в `record_check_out`

```python
if house.manual_status == "free":
    raise ValueError("Нечего выселять — домик free")
pending = s.query(GuestStay).filter_by(
    house_id=house_id,
    status="pending_check",
).first()
if pending:
    raise ValueError(f"Висит неверифицированное выселение: stay #{pending.id}")
```

### 4.5 `set_house_status()` (admin-only)

```python
def set_house_status(house_id, new_status, admin_worker_id, reason):
    # 'free' → close active stays as 'manually_closed', cancel tasks, payouts=0
    # 'busy' → close pending_check stays, cancel tasks, payouts=0
    # Обновить house.manual_status* с reason и admin_worker_id
    # Вернуть house
```

---

## 5. Верификации (sensor_verifier.py)

### 5.1 `verify_check_in v3.1` (Олег 2026-07-05 18:02)

**Правило Олега:** `in_range` НЕ должен сам верифицировать заселение. `distance=3.5м в пустой комнате = фантом мебели`.

```python
motion_above = [e for e in events if e.motion_energy >= MOTION_THRESHOLD]
has_presence = any(e.presence_score >= PRESENCE_SCORE for e in events)
# in_range УБРАН:
result.verified = (len(motion_above) >= 1 or has_presence)
result.confidence = 0.7 if len(motion_above) == 0 else 0.9
```

### 5.2 `verify_check_out v3.2` (Олег 2026-07-05 17:30)

**Правило Олега:** motion=0 = "никого нет" = VERIFIED, даже если LD2410C фантомит (presence=100).

```python
motion_above = [e for e in events if e.motion_energy >= MOTION_THRESHOLD]
if len(motion_above) == 0:
    if result.has_presence:
        result.verified = True
        result.confidence = 0.7
        result.error_message = "motion=0, presence phantom (LD2410C)"
    else:
        result.verified = True
        result.confidence = 0.9
else:
    result.verified = False
    result.status = "failed"
```

- check_out окно: `[start_ts, start_ts + 180s]`
- grace: `[+180s, +300s]`

### 5.3 `verify_cleaning_started`

```python
motion_n = len(motion_above)
if motion_n >= 3:
    verified = True, conf=min(1.0, motion_n/6), status="verified"
elif motion_n >= 1:
    verified = True, conf=0.5, status="verified_weak"
else:
    verified = False, conf=0.0, status="failed"
```

**`min_motion_events=3`** — минимум 3 motion-события (energy≥30) в 3 мин.

---

## 6. Activity Engine (activity_engine.py)

### 6.1 Pipeline

1. `resample_to_minutes(events, ...)` — bucketing по 1 мин
2. `_find_runs(buckets, pause_tolerance_min=2)` — склейка runs с допуском паузы 2 мин
3. `calculate_verified_minutes(buckets, ..., min_continuous_run_min=1)` — сумма runs ≥1 мин
4. `verification_ratio = verified_min / claimed_min`
5. `calculate_payout(verified_min, rate_per_min)` — **минимум 5 мин** для payout

### 6.2 DEFAULTS (v.B, 2026-07-05 15:10)

```python
DEFAULTS = {
    "motion_threshold": 5,
    "pause_tolerance_sec": 120,
    "min_continuous_run_min": 1,
    "anomaly_gap_min": 30,
    "sensor_offline_grace_sec": 60,
    "default_rate_per_min": 10.0,
    "min_payout_min": 5,
}
```

### 6.3 `calculate_payout(verified_min, rate_per_min)`

```python
if verified_min < min_payout_min:  # 5
    return 0.0
return verified_min * rate_per_min
```

---

## 7. Sensify Glass API

### 7.1 Endpoints

```
GET /api/dashboard/rooms              # список комнат + presence
GET /api/dashboard/summary?room_id=   # last event + stats_5min + data_age_sec
GET /api/dashboard/timeseries?room_id=&range=5m|1h|24h  # confidence, energy, distance
GET /api/dashboard/events?room_id=&limit=50  # raw events
```

### 7.2 Confidence fix

- **rooms:** `confidence_pct = max(motion_energy, static_energy)`
- **timeseries:** `confidence = max(max_motion_energy, max_static_energy, avg_static_energy)` per bucket
- Больше НЕ зависит от `detection_resolution_cm` (она константа 75)

### 7.3 Phantom filter

В `database.py` (HP):
- последние 10 events → distance variance < 0.3м → `presence=False`
- motion < 5 + неизменный distance → фантом мебели

---

## 8. sensors_config.json — структура

**ВАЖНО:** VPS и HP-файлы должны быть **структурно идентичны** (filter только в nodes, не в global).

```json
{
  "global": {
    "db_write_interval_sec": 1.0,
    "hysteresis": {"hold_empty_sec": 30}
  },
  "nodes": {
    "0": {
      "filter": {
        "min_motion_energy": 30,
        "min_static_energy": 30,
        "min_presence_score": 30,
        "max_distance_m": 4.0,
        "ignore_distance_below_m": 0.3
      },
      "room_id": "room1"
    },
    "1": {
      "filter": {
        "min_motion_energy": 30,
        "min_static_energy": 30,
        "min_presence_score": 30,
        "max_distance_m": 5.0,
        "ignore_distance_below_m": 0.3
      },
      "room_id": "room2"
    }
  }
}
```

**Калибровка v2 (2026-07-05 13:14):** Анализ 806 events в пустом room2 за 15 мин: static 0-19 = 99% шума → `min_*=30` отсекают шум.

---

## 9. БД (sensify.db)

### 9.1 Таблицы

| Таблица | Колонки (основные) | Назначение |
|---------|---------------------|-----------|
| `owners` | id, telegram_id, name | Владелец (Олег) |
| `workers` | id, telegram_id, name, is_admin, total_cleanings, total_verified_min | Работники |
| `houses` | id, node_id, room_id, name, rate_rub_per_min, checkin_rate_rub, checkout_rate_rub, manual_status, manual_status_at, manual_status_reason, manual_status_set_by | Домики |
| `guest_stays` | id, house_id, worker_id, check_in_ts, check_out_ts, check_in_verified, check_in_verified_at, check_out_verified, check_out_verified_at, checkin_payout_rub, checkout_payout_rub, status, notes | Заселения/выселения |
| `cleaning_sessions` | id, house_id, worker_id, start_ts, end_ts, start_verified, start_confidence, claimed_min, verified_min, payout_rub, rate_per_min, status | Уборки |
| `event_verifications` | id, guest_stay_id, cleaning_session_id, check_type, window_sec, trigger_ts, completed_at, verified, confidence, status, evidence_json | Лог верификаций |
| `cleaning_tasks` | id, house_id, triggered_by_stay_id, claimed_by_worker_id, status, broadcast_at, claimed_at, completed_at, created_via, notes | Задачи |

### 9.2 Stay статусы

| Статус | Значение | Устанавливается |
|--------|----------|-----------------|
| `active` | Гость в домике (check_in verified или ждёт) | `record_check_in` |
| `pending_check` | verify не прошёл (FAILED), ждёт админа | `_delayed_verify` (FAILED) или `_startup_recovery` |
| `manually_closed` | Админ закрыл через `/pending` или `set_house_status` | `on_stay_close_action` / `set_house_status` |
| (deleted) | `check_out_ts` установлен, stay завершён | `record_check_out` |

### 9.3 Payout формула (per house, per period)

```
checkin_payout = check_ins_verified * house.checkin_rate_rub    # 50₽
checkout_payout = check_outs_verified * house.checkout_rate_rub # 50₽
cleaning_payout = sum(cleaning_sessions.verified_min * rate)    # 8.3₽/мин
total_payout = checkin_payout + checkout_payout + cleaning_payout
```

---

## 10. Inline-кнопки и UI

### 10.1 `/admin_houses` панель

```
🏘 Панель домов

Домик 1 (id=1): 🟢 свободен

[🟢 Свободен Домик 1] [🔴 Занят Домик 1]
[🟢 Свободен Домик 2] [🔴 Занят Домик 2]
```

При нажатии `🟢 Свободен` → бот просит причину → `set_house_status(house, 'free', reason)`.

### 10.2 `/pending` панель

```
📋 Заселения/выселения (1):

Stay #10 (Домик 2)
   Заселение: ⏳ | Выселение: ⏳
   🕒 04.07 20:58 MSK

[🔧 Закрыть #10] [⏸ Оставить #10]
```

Подменю закрытия:
```
🔧 Закрытие Stay #10 (Домик 2)
[💰 Всё с выплатой] [✅ Всё без выплаты]
[💰 Только заселение] [💰 Только выселение]
[❌ Отмена]
```

### 10.3 Уведомление о FAILED verify

```
⚠️ Верификация НЕ пройдена
🏠 Домик 2 (id=2)
📋 check_in
👤 Stay #11
🕒 04.07 20:23 MSK
💬 Причина: motion=0, presence phantom...

[🟢 Свободен Домик 2] [🔴 Занят Домик 2]
[✅ Закрыть stay #11] [⏸ Оставить]
```

### 10.4 Уведомления работнику

```
✅ Заселение в Домик 2 подтверждено датчик
   Уверенность: 67%
   К оплате: 50₽
   📋 Stay #11
```

Или после админ-закрытия:
```
✅ Заселение в Домик 2 подтверждено админ
   📋 Stay #10
   💬 Админ Олег закрыл stay #10
```

---

## 11. Startup Recovery (Олег 2026-07-05 20:15)

При рестарте бота in-flight `_delayed_verify` убиваются. `_startup_recovery()` находит stuck stays (`active` без verified >5 мин) → `pending_check` + уведомление админам.

```python
async def _startup_recovery():
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
    stuck = s.query(GuestStay).filter(
        GuestStay.status == "active",
        GuestStay.check_in_verified.is_(None),
        GuestStay.check_in_ts < cutoff,
    ).all()
    ...
```

---

## 12. Известные баги и gotchas

### 12.1 `UnboundLocalError: SessionLocal` в `_delayed_verify`

**Причина:** Внутри `_delayed_verify` ниже по коду был `from collector.database import SessionLocal`. Python считает переменную локальной, даже если выше есть модульный import.

**Фикс:** убрать дублирующий import, оставить только модульный (строка 35).

### 12.2 Двойной handler на `stay_*`

**Причина:** `@dp.callback_query(F.data.startswith("stay_"))` ловил ВСЁ, включая `stay_pay_all`. `edit_message_text` с тем же контентом → TelegramBadRequest.

**Фикс:** фильтр `F.data.startswith("stay_close") | F.data.startswith("stay_keep")`.

### 12.3 Telegram ConflictError при двух polling instances

**Причина:** При рестарте старый процесс не успевает умереть → два polling → `terminated by other getUpdates request`.

**Фикс:** аккуратный restart:
```bash
PIDS=$(ps -eo pid,cmd --no-headers | grep -F 'collector.worker_bot' | grep -v 'bash -c' | awk '{print $1}')
for P in $PIDS; do kill -9 $P 2>/dev/null; done
sleep 4  # обязательно!
nohup ./venv/bin/python3 -m collector.worker_bot >> logs/bot.out.log 2>&1 &
```

**НИКОГДА:**
- `pkill -f worker_bot`
- `pgrep -af '[w]orker_bot'`
- `kill -9 PID ... | ...`

### 12.4 HTML теги в Telegram

**Фикс:** использовать `ID_ДОМИКА` (подчёркивания), без угловых скобок.

### 12.5 LD2410C фантом

**Фикс (verify_check_out v3.2):** motion=0 → VERIFIED независимо от presence.  
**Фикс (verify_check_in v3.1):** in_range убран из verified условия.  
**Фикс (UI phantom filter):** distance variance < 0.3м в 10 events → presence=False.

### 12.6 ESP32 SDK NVS ≠ Arduino Preferences

**Фикс v6.1:** `WiFi.persistent(false)` + `WiFi.disconnect(true, true)`. Без этого Captive Portal не поднимается после сохранённых creds.

---

## 13. Чек-лист для нового девопса

### Первый деплой
- [ ] Скопировать `collector/` целиком
- [ ] Создать `venv`, поставить зависимости (aiogram 3.x, SQLAlchemy 2.x, FastAPI, paramiko, requests)
- [ ] Создать `data/sensify.db` (SQLite)
- [ ] Запустить миграцию (создаст таблицы)
- [ ] Добавить воркеров: `INSERT INTO workers (name, telegram_id, is_admin) VALUES (...)`
- [ ] Добавить домики: `INSERT INTO houses (name, node_id, room_id, rate_rub_per_min, checkin_rate_rub, checkout_rate_rub) VALUES (...)`
- [ ] Установить systemd unit `lesnaya-bot.service` (если нужен autostart)
- [ ] Настроить Tailscale Funnel для публичного URL
- [ ] Проверить `auto-recovery.sh` в WSL cron
- [ ] Прошить платы v6.1 и настроить через Captive Portal

### Обновление кода
- [ ] `git pull` (или `sftp_upload.py`)
- [ ] **Убить ВСЕ** PID бота: `ps -eo pid,cmd | grep -F 'collector.worker_bot'`
- [ ] `kill -9 <PID>` для каждого
- [ ] `sleep 4` (обязательно)
- [ ] Запустить бота: `nohup ./venv/bin/python3 -m collector.worker_bot >> logs/bot.out.log 2>&1 &`
- [ ] Проверить `tail logs/bot.out.log`
- [ ] `/admin_houses` в боте — должен ответить

---

## 14. Контакты и доступ

- **VPS SSH:** `openclaw@2.27.1.2:2091`, ключ `~/.ssh/id_ed25519_vps`
- **Tailscale HP:** `https://desktop-l3gkj27.tail7ed80f.ts.net`
- **Bot:** @WorkerControlSAI_bot, id=8852607463
- **Workers в БД:**
  - #1 Иванова М., telegram_id=None
  - #2 **Олег Коновалов** (владелец), telegram_id=338690918, **is_admin=1**
  - #3 Мария Коновалова, telegram_id=868147219
  - #4 **Привет (=Игорь-тестер)**, telegram_id=360810419 (payout=0₽)
- **Houses в БД:**
  - #1 Домик 1, node_id=0, room_id=room1
  - #2 Домик 2, node_id=1, room_id=room2

---

## 15. TODO и следующие шаги

- [ ] **Этап B:** бот @WorkerControlSAI_bot использует данные датчика (заселение/выселение/уборка)
- [ ] **Этап C:** `/skazka/` на duckdns (или Tailscale Funnel напрямую)
- [ ] Прошить **Домик 2** v6.1
- [ ] Полевой тест у Игоря: заселение → уборка → выселение (с реальным гостем)
- [x] Синхронизировать `/home/oleg/pilot-docs/` и `/home/oleg/lesnaya-skazka-bot/LESNAYA-SKAZKA-ARCH.md` с `workspace/pilot-docs/` ✅ 2026-07-12 15:50

---

**Канон:** `/home/oleg/.openclaw/workspace/pilot-docs/00-LESNAYA-SKAZKA-ARCH.md`  
**Индекс:** `/home/oleg/.openclaw/workspace/pilot-docs/00-INDEX.md`
