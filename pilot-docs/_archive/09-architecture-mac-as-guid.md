> # ⚠️ SUPERSEDED — НЕ ИСПОЛЬЗОВАТЬ КАК ИСТОЧНИК ПРАВДЫ ⚠️
>
> Этот файл заменён новой структурой `/pilot-docs/00-11`.
> См. **[`_archive/README.md`](./README.md)** для маппинга legacy → новые доки.
>
> Возможно, тут есть **ошибки и устаревшая информация**. Всегда проверяй в актуальных доках.
>
> ---

# 09-architecture-mac-as-guid.md

**Дата:** 2026-07-14, поздний вечер  
**Статус:** ✅ РЕАЛИЗОВАНО И ПРОВЕРЕНО  
**Автор:** Matilda (по итогам диалога с Олегом)

---

## 🏛 Архитектура: MAC = GUID платы

### Принцип

> **MAC-адрес (из eFuse ESP32) = неизменный GUID платы.**
> К MAC привязываются:
> - `node_id` (1, 2, 3, ... стабильно) — **назначается один раз при ПЕРВОЙ регистрации**
> - `room_id` (название домика) — **обновляется при каждом новом Captive Portal setup**
> 
> **Следующая плата с ДРУГИМ MAC** → свой `node_id = MAX(existing) + 1`  
> **Та же плата в новой WiFi-сети с тем же MAC** → используется уже привязанный `node_id`

### Поток регистрации

```
[Плата ESP32]                              [Backend collector/main.py]              [SQLite]
   │                                              │                                      │
   │ 1. Captive Portal setup                      │                                      │
   │    (SSID, password, room name)               │                                      │
   │                                              │                                      │
   │ 2. WiFi connect, get IP                      │                                      │
   │                                              │                                      │
   │ 3. POST /ingest:                             │                                      │
   │    {mac: "E0:72:A1:...",                     │                                      │
   │     node_id: 0,    ← "не знаю"               │                                      │
   │     room_id: "Домик 1"}                      │                                      │
   │ ─────────────────────────────────────────►   │                                      │
   │                                              │ 4. SELECT * FROM devices             │
   │                                              │    WHERE mac_address = "E0:72:..."   │
   │                                              │ ────────────────────────────────────►│
   │                                              │                                      │
   │                                              │ 5a. ЕСЛИ НАЙДЕН:                    │
   │                                              │     UPDATE devices SET               │
   │                                              │       house_name = "Домик 1",        │
   │                                              │       last_seen_at = NOW()           │
   │                                              │     effective_node_id = node_id      │
   │                                              │     (room_id обновляется!)           │
   │                                              │                                      │
   │                                              │ 5b. ЕСЛИ НЕ НАЙДЕН:                  │
   │                                              │     SELECT MAX(node_id) FROM devices │
   │                                              │     new_node_id = MAX + 1 (или 1)    │
   │                                              │     INSERT INTO devices (...)        │
   │                                              │     effective_node_id = new_node_id  │
   │                                              │                                      │
   │                                              │ 6. INSERT INTO events                │
   │                                              │    (node_id, room_id, mac, ...)      │
   │                                              │ ────────────────────────────────────►│
   │                                              │                                      │
   │ 7. Response:                                 │                                      │
   │    {ok: true, node_id: 1,                    │                                      │
   │     room_id: "Домик 1",                      │                                      │
   │     mac: "E0:72:A1:..."}                     │                                      │
   │ ◄─────────────────────────────────────────   │                                      │
```

### Схема БД (ключевые таблицы)

```sql
-- devices: MAC = primary identifier
CREATE TABLE devices (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    node_id       INTEGER NOT NULL,    -- 1, 2, 3... (UNIQUE)
    house_name    VARCHAR(64) NOT NULL, -- "Домик 1" (обновляется при Captive)
    mac_address   VARCHAR(32),         -- "E0:72:A1:D6:38:B0" (GUID, из eFuse)
    added_at      DATETIME,
    last_seen_at  DATETIME,
    notes         VARCHAR(256)
);
CREATE UNIQUE INDEX ix_devices_node_id ON devices(node_id);

-- events: журнал присутствия
CREATE TABLE events (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ts              DATETIME NOT NULL,
    room_id         VARCHAR(64),    -- "Домик 1" (из devices.house_name или payload)
    source          VARCHAR(32),    -- "ld2410_diag", "csi_node", "test"
    node_id         INTEGER,        -- 1, 2, 3... (резолвится через MAC)
    mac             VARCHAR(32),    -- "E0:72:A1:D6:38:B0" (из payload с v6.3+)
    presence        BOOLEAN,
    distance_m      REAL,
    -- ... mmWave, RSSI, motion_energy, static_energy, и т.д.
);
CREATE INDEX ix_events_ts ON events(ts);
CREATE INDEX ix_events_room_id ON events(room_id);
CREATE INDEX ix_events_room_ts ON events(room_id, ts);

-- houses: для бота (cleaning_sessions, guest_stays)
-- Сейчас НЕ используется Sensify Glass UI
-- (UI читает напрямую из devices.house_name)
-- Это означает: бэкенд collector НЕ создаёт houses автоматически
CREATE TABLE houses (
    id INTEGER PRIMARY KEY,
    owner_id INTEGER,
    name VARCHAR(128),      -- "Домик 1"
    code VARCHAR(32),       -- "домик_1" (lowercase)
    node_id INTEGER,        -- 1, 2, 3...
    room_id VARCHAR(64),    -- "домик_1"
    -- ...
);
```

### Где в коде

**Бэкенд auto-register** (`/home/oleg/room-monitor/collector/main.py:180-232`):
```python
# Если node_id=0 (или неизвестен) и mac есть — auto-assign node_id=MAX+1 для этого MAC
# Плата шлёт mac + node_id=0; API резолвит node_id по MAC, создаёт Device+House если надо.

effective_node_id = event.node_id
if event.mac:
    mac_norm = event.mac.strip().upper()
    dev = add_or_update_device_by_mac(mac_norm, house_name_for_mac)
    if dev and dev.node_id and dev.node_id != 0:
        effective_node_id = dev.node_id
    _log.info("MAC auto-register: mac=%s → node_id=%s house=%s",
              mac_norm, effective_node_id, house_name_for_mac)
```

**Прошивка ESP32** (текущая версия `v6.3.2-efuse-mac-le`):
- `src/main.cpp:99-140` — JSON payload содержит `mac: "%s"` с `MAC_STR`
- `src/main.cpp:308-322` — `MAC_STR` заполняется через `ESP.getEfuseMac()` (little-endian → canonical `E0:72:A1:D6:38:B0`)
- `WIFI_SSID_DEF`, `WIFI_PASSWORD_DEF`, `NODE_ID_DEF=1` (fallback) в NVS

**Плата шлёт `node_id=1` всегда** (т.к. у неё `NODE_ID_DEF=1` в NVS, не меняется). Бэкенд **может переписать** `node_id` если найдёт device по MAC. Но т.к. у нас одна плата и node_id совпадают — это не критично.

---

## 🧪 Проверка 14.07.2026 ~23:20 MSK

**До (12-14.07):** мусор в БД (`devices.id=2,3` с перевёрнутым MAC, `events.node_id=2,3`, `houses.id=3 'node_1'`).

**Действия (Фаза 1-3):**

| Шаг | Что | Результат |
|---|---|---|
| 1 | `DELETE FROM devices WHERE id IN (2,3)` | мусор от v6.3/v6.3.1 убран |
| 1 | `DELETE FROM houses WHERE id=3 AND name='node_1'` | загадочная запись убрана |
| 1 | `DELETE FROM events WHERE node_id=0 AND mac IS NULL` | старая тестовая плата без MAC (1837 rows) |
| 2 | `DELETE FROM devices` (вся таблица) | чистый лист |
| 2 | `DELETE FROM events` (вся таблица, 327196 rows) | чистый лист |
| 2 | `DELETE FROM houses` (вся таблица) | чистый лист |
| 3 | Бэкенд **автоматически** создал `devices.id=1, node_id=1, house_name='Домик 1'` | MAC=`E0:72:A1:D6:38:B0` |

**После:** ✅ Чистая база с **1 device = Node 1 = Домик 1 = MAC E0:72:A1:D6:38:B0**.

**Бэкап:** `/home/oleg/room-monitor/sensify.db.bak.before-zero-out` (73 MB) — рядом с `sensify.db`.

---

## 🔄 Будущие регистрации

### Сценарий 1: Вторая плата с ДРУГИМ MAC приходит в Captive

```
1. Олег делает Captive Portal setup для второй платы
2. Олег вводит room name = "Домик 2"
3. Плата подключается к WiFi
4. Плата шлёт POST /ingest {mac: "AA:BB:CC:...", node_id: 0, room_id: "Домик 2"}
5. Бэкенд: SELECT FROM devices WHERE mac = "AA:BB:CC:..."
   → не найдено (новый MAC)
6. Бэкенд: SELECT MAX(node_id) FROM devices → 1
7. Бэкенд: INSERT INTO devices (node_id=2, house_name='Домик 2', mac_address='AA:BB:CC:...')
8. Бэкенд: INSERT INTO events (node_id=2, room_id='Домик 2', mac='AA:BB:CC:...')
9. Плата получает {ok: true, node_id: 2, room_id: "Домик 2"}
```

### Сценарий 2: Первая плата (MAC=E0:72:A1:D6:38:B0) приходит в новую WiFi-сеть

```
1. Плата подключается к новому WiFi
2. Плата шлёт POST /ingest {mac: "E0:72:A1:D6:38:B0", node_id: 0, room_id: "..."} 
   (room_id из последнего Captive — НЕ сбрасывается автоматически)
3. Бэкенд: SELECT FROM devices WHERE mac = "E0:72:A1:D6:38:B0"
   → НАЙДЕНО (id=1, node_id=1, house_name='Домик 1')
4. Бэкенд: UPDATE devices SET house_name=room_id_from_payload, last_seen_at=NOW()
   (room_id обновляется если изменился)
5. effective_node_id = 1 (из существующей записи)
6. events: node_id=1, room_id=новый
```

**Важно:** `node_id=1` остаётся **навсегда** привязан к `E0:72:A1:D6:38:B0`. Даже если плата «пропадёт» из сети, а потом вернётся — `node_id=1` тот же.

---

## 🔧 Open issues / Future work

1. **`houses` таблица** — не создаётся автоматически бэкендом. Sensify Glass UI читает `devices.house_name`. Бот использует `houses` для `cleaning_sessions`/`guest_stays`. Возможно стоит:
   - Либо бэкенд создаёт `houses` синхронно с `devices`
   - Либо бот создаёт `houses` при первом `checkin`

2. **Multiple devices с одним MAC** — UNIQUE constraint только на `node_id`, не на `mac_address`. Если кто-то руками сделает дубликат — бэкенд `add_or_update_device_by_mac()` должен справляться (вернёт существующую).

3. **Фаза 4 — Sensify Glass UI 3 бага:**
   - История confidence всегда 25%
   - Легенда «Уверенность» лишняя
   - «Отсутствует» в истории когда плитка «Неподвижен»

4. **NODE_ID_DEF на плате** = 1 захардкожен. Сейчас совпадает с бэкендом, но это костыль. Плата в будущем может слать `node_id=0` всегда (тогда бэкенд всегда резолвит по MAC).

---

## 📂 File locations

| Что | Где |
|---|---|
| Прошивка | `/home/oleg/projects/ld2410-lesnaya/` (tag `v6.3.2-efuse-mac-le`) |
| Бэкап прошивки | `/home/oleg/.openclaw/workspace/firmware-backups/firmware-v6.3.2-efuse-mac-le.bin` |
| Бэкенд | `/home/oleg/room-monitor/collector/main.py:180-232` (MAC auto-reg) |
| БД | `/home/oleg/room-monitor/sensify.db` |
| Бэкап БД | `/home/oleg/room-monitor/sensify.db.bak.before-zero-out` (73 MB) |
| Sensify Glass | (TBD) — `dashboard/` |
| Pilot docs | `/home/oleg/.openclaw/workspace/pilot-docs/` |
