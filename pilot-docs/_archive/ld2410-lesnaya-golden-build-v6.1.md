> # ⚠️ SUPERSEDED — НЕ ИСПОЛЬЗОВАТЬ КАК ИСТОЧНИК ПРАВДЫ ⚠️
>
> Этот файл заменён новой структурой `/pilot-docs/00-11`.
> См. **[`_archive/README.md`](./README.md)** для маппинга legacy → новые доки.
>
> Возможно, тут есть **ошибки и устаревшая информация**. Всегда проверяй в актуальных доках.
>
> ---

# LD2410-lesnaya — Golden Build v6.1.0 (2026-07-12)

**Status: PRODUCTION. Both Домик 1 (tested) and Домик 2 (pending) should run this.**

Олег подтвердил **15:32 12.07.2026**: "Получилось! Датчик в сети!!!"
Captive Portal полный цикл пройден: phone → AP `SensWifiSetup` → form → save → STA WiFi → events → Glass.

## Commit & SHA

| Item | Value |
|---|---|
| **Tag** | `v6.1.0-captive-portal` |
| **Commit** | `8ebecf5c133b021142620674881f8653d1da3cc7` |
| **Branch** | `master` |
| **Firmware .bin SHA-256** | `bb03cef88313eec1a60a85200592ea9ab51f78cf480bbdbd38012b917b409ddc` |
| **Firmware .bin size** | 1 117 344 bytes (1.12 MB) |
| **Firmware .bin path** | `/home/oleg/projects/ld2410-lesnaya/firmware-v6-captive-portal.bin` |
| **Backup .bin** | `/home/oleg/.openclaw/workspace/firmware-backups/firmware-v6-captive-portal.bin` |

## Git tree (commit `8ebecf5`)

```
.gitignore
README.md
platformio.ini
src/captive.cpp        (211 lines)
src/captive.h          (26 lines)
src/main.cpp           (392 lines, with v6.1 fix)
```

## Что в v6.1 по сравнению с v5.0.0-prod

| Фича | v5.0.0-prod | v6.1.0-captive-portal |
|---|---|---|
| Sensify Glass API ingest | ✅ | ✅ (тот же JSON) |
| LD2410 factory reset + engineering | ✅ | ✅ (без изменений) |
| Per-gate energy (9 gates × 2 types) | ✅ | ✅ |
| distance_m + motion/static_distance_m | ✅ | ✅ |
| Confidence = max(motion_energy, static_energy) | ✅ | ✅ |
| **Captive Portal (phone onboarding)** | ❌ | ✅ |
| **NVS namespace "wifi" (ssid/pass/room/ingest)** | ❌ | ✅ |
| **AP fallback "SensWifiSetup" при отсутствии creds** | ❌ | ✅ |
| **WiFi.persistent(false)** (не сохраняет SDK creds) | ❌ | ✅ |

## Что зафиксировано (v6.1 fix от v6.0)

v6.0 Captive Portal не поднимался, потому что:
- ESP32 SDK хранит WiFi creds **отдельно** от Arduino Preferences
- `prefs.clear()` стирал только наш namespace "wifi", но SDK creds оставались
- `WiFi.begin()` без аргументов использовал SDK creds → авто-connect к "348"
- Captive Portal никогда не запускался

v6.1 fix:
1. `WIFI_SSID[0] = '\0'` когда captiveLoadCredentials() == false (стирает дефолты)
2. `WiFi.persistent(false)` — больше не сохраняет creds в SDK
3. `WiFi.disconnect(true, true)` — чистит SDK creds при boot
4. Двойной wipe NVS: до прошивки + после (финальная зачистка SDK)
5. `WiFi.mode(WIFI_AP_STA)` — даёт безопасный fallback (STA не дропает во время AP)

## Hardware / Wiring (без изменений с v5)

| Signal | ESP32-S3 GPIO | LD2410C |
|---|---|---|
| RX | **GPIO 18** | TX |
| TX | **GPIO 17** | RX |
| VCC | 3.3V | VCC (НЕ 5V) |
| GND | GND | GND |

- Baud: **256000**
- Auto-probe: перебирает 4 пинов × 4 скорости, fallback на UART1/RX=18/TX=17

## Rollback SOP

### Если надо ОТКАТИТЬСЯ на v5.0.0-prod (Sensify Glass без Captive Portal)

```bash
cd /home/oleg/projects/ld2410-lesnaya

# 1. Снять текущую прошивку (опционально, для чистоты)
git stash list  # проверяем что нет несохранённого
git checkout v5.0.0-prod
# или
git checkout aa55f81

# 2. Пересобрать (без captive.cpp/h)
# v5 не имеет captive.cpp — pio соберёт только main.cpp
/home/oleg/.local/bin/pio run

# 3. Прошить
/home/oleg/.local/bin/pio run -t upload

# 4. NVS остаётся, плата подключится к последней WiFi ("348")
# 5. После отката: на v5 Captive Portal недоступен — для смены WiFi надо 
#    вручную прошить с новыми WIFI_SSID/PASSWORD в src/main.cpp

# 6. Вернуться обратно
git checkout master  # вернёт v6.1
```

### Если хочется прошить v5 .bin (без пересборки)

```bash
esptool.py --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x0 /home/oleg/.openclaw/workspace/firmware-backups/firmware-v5.bin
# SHA-256: 8ede3e7b871ed3e6fb82ee3e941cc3a2dbeaf610d86d1dec80dd98f5de73a8b2
```

### Если надо ОТКАТИТЬСЯ на v6.1.0 (текущий HEAD)

(если кто-то случайно переключил branch)

```bash
cd /home/oleg/projects/ld2410-lesnaya
git checkout v6.1.0-captive-portal
/home/oleg/.local/bin/pio run -t upload
```

## Как Игорь подключает плату (v6.1 — Captive Portal flow)

1. **Включить плату** (5-7 сек boot)
2. **Если NVS пуст** (новая плата / factory reset) → AP `SensWifiSetup` (открытая) поднимается
3. **Телефон → Wi-Fi → SensWifiSetup** → подключиться
4. **Captive detection сработает** (iOS/Android/Windows) → откроется форма автоматом
   - Если не открылась: вручную `http://192.168.4.1/`
5. **Заполнить форму:**
   - SSID Wi-Fi (например, `DomIgor_5G`)
   - Пароль Wi-Fi
   - **Название домика** (например, `Домик 3`)
   - Ingest URL (по умолчанию `https://desktop-l3gkj27.tail7ed80f.ts.net/ingest`)
6. **«Сохранить и подключиться»** → плата перезагрузится
7. **STA WiFi подключается** → AP SensWifiSetup исчезает
8. **Через 5-10 сек** events начнут идти в Glass
9. **Проверить:** `https://desktop-l3gkj27.tail7ed80f.ts.net/dashboard/?room=Домик%203`

## Factory reset платы (если надо стереть WiFi creds)

```bash
esptool.py --port /dev/ttyACM0 --chip esp32s3 erase_region 0x9000 0x5000
# Это стирает И наш namespace "wifi", И SDK WiFi creds
# После этого плата при следующей загрузке поднимет AP SensWifiSetup
```

## Чек-лист после прошивки (verification)

```bash
# 1. Должен появиться NVS log
screen /dev/ttyACM0 115200
# Ожидаем:
#   [NVS] no credentials — captive portal required
#   [CAPTIVE] AP 'SensWifiSetup' OK, IP=192.168.4.1

# 2. Events идут в БД
sqlite3 /home/oleg/room-monitor/sensify.db \
  "SELECT id, ts, presence, distance_m, static_energy FROM events WHERE node_id=1 ORDER BY id DESC LIMIT 5"

# 3. Glass API отвечает
curl "http://127.0.0.1:8000/api/dashboard/summary?room_id=Домик%201" | python3 -m json.tool
# Должно быть: presence: 1, data_age_sec < 5
```

## Lessons (зафиксировать в MEMORY.md)

1. **ESP32 SDK NVS ≠ Arduino Preferences NVS** — `prefs.clear()` не удаляет SDK WiFi creds. Captive Portal требует `WiFi.persistent(false)` + `WiFi.disconnect(true, true)`.
2. **WiFi.mode(WIFI_AP_STA)** — даёт безопасный fallback, не дропает STA когда поднимается AP.
3. **Captive detection endpoints** (`/hotspot-detect.html`, `/generate_204`, `/ncsi.txt`) — обязательны для iOS/Android/Windows, иначе браузер не откроет форму автоматом.
4. **AP не блокирует STA connect** — параллельная работа в dual mode.
5. **GPIO 18=RX, GPIO 17=TX @ 256000** — единственная рабочая пара для этой платы.
6. **Factory reset + engineering mode** — надёжный способ восстановить LD2410C после мусорных конфигов.

## Что осталось (не зафиксировано в v6.1)

- [ ] **Этап B**: бот @WorkerControlSAI_bot использует данные датчика (заселение/выселение/уборка)
- [ ] **Этап C**: починить `/skazka/` на duckdns (или пользоваться Tailscale Funnel)
- [ ] Прошить **Домик 2** v6.1
- [ ] Полевой тест у Игоря: заселение → уборка → выселение (с реальным гостем)
