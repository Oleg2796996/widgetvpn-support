# 06 — Backups и Recovery: где что лежит для отката

> **TL;DR:** Все важные данные (firmware, БД, UI, код) имеют бэкапы. **Правило:** перед любым изменением — сделать свой backup с датой в имени. Готовые бэкапы лежат рядом с активными файлами с суффиксом `.bak` или `.bak-DATE`.

**Snapshot:** 2026-07-17 05:34 UTC
**Compiled by:** Matilda 🦞

---

## 1. Правила backup'а

### 1.1 Перед изменением

```bash
# Общий паттерн
cp <file> <file>.bak-$(date +%Y-%m-%d-%H%M)
```

**Примеры:**
```bash
# UI
cp /home/oleg/room-monitor/dashboard/index.html \
   /home/oleg/room-monitor/dashboard/index.html.bak-$(date +%Y-%m-%d-%H%M)

# БД
cp /home/oleg/room-monitor/sensify.db \
   /home/oleg/room-monitor/sensify.db.bak-$(date +%Y-%m-%d-%H%M)

# worker_bot
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 \
  "cp /home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py \
        /home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py.bak-\$(date +%Y-%m-%d-%H%M)"
```

### 1.2 Сразу удалять мусор

Не оставлять старые `.bak` от тестов, которые ушли в /dev/null.

**Текущий мусор (на 2026-07-17):**
- `/tmp/cf-new.bin`, `/tmp/cf-test.bin`, `/tmp/cf-wget.bin` (от 15.07, мусор от тестов Cloudflare tunnel) — **удалить**:
  ```bash
  rm -f /tmp/cf-*.bin /tmp/cf-quick.log
  ```
- `/home/oleg/bin/cloudflared` (11 MB, не используется) — **удалить**:
  ```bash
  rm /home/oleg/bin/cloudflared
  ```
- В `sensify.db` на HP — dead devices:
  - id=3, `house_name='test'`, mac=`TEST:11:22:33:44:55:66`
  - id=4, `house_name='unknown_0'`, mac=NULL
  - Очистить:
    ```bash
    sqlite3 /home/oleg/room-monitor/sensify.db <<'SQL'
    DELETE FROM devices WHERE id IN (3, 4);
    DELETE FROM events WHERE house_name IN ('test', 'unknown_0') OR room_id IN ('test', 'unknown_0');
    SQL
    ```

---

## 2. Firmware (ESP32-S3)

### 2.1 Где бэкапы

| Файл | Размер | Описание |
|---|---|---|
| `firmware-v6.3.2-efuse-mac-le.factory.bin` | 1,183,280 | ⭐ **GOLDEN BUILD** — то, что в проде |
| `firmware-v6.3.2-efuse-mac-le.bin` | 1,117,744 | Только app (без bootloader/partition) |
| `firmware-v6.3.1-efuse-mac.bin` | 1,117,744 | v6.3.1, eFuse с big-endian багом (deprecated) |
| `firmware-v6.3-mac-auto-reg.bin` | 1,117,712 | v6.3, auto-reg через WiFi.macAddress (deprecated) |
| `firmware-v6.2-captive-html.bin` | 1,117,552 | v6.2, Captive без MAC (legacy) |
| `firmware-v6.1.0-*.bin` (8 файлов) | 1,181,000±200 | v6.1 эксперименты (deprecated) |
| `firmware-v6-captive-portal.bin` | 1,117,344 | v6.0 (legacy) |
| `firmware-v5.bin` | 1,066,992 | v5 (legacy) |

**SHA-256 GOLDEN:** `f529f7e46c3fde1539c4e3f8166ae27b93b1ef46fba31df942a5a917554fc121`
**Тег:** `v6.3.2-efuse-mac-le`
**Git commit:** `366afcd`

### 2.2 Путь

```
/home/oleg/.openclaw/workspace/firmware-backups/   # все .bin
/home/oleg/projects/ld2410-lesnaya/                # исходники (git)
/home/oleg/projects/ld2410-lesnaya/.pio/build/esp32-s3/  # build output
```

### 2.3 Rollback

```bash
# К v6.2 (Captive, без MAC)
cd /home/oleg/projects/ld2410-lesnaya
git checkout v6.2.0-captive-html
~/.platformio/penv/bin/pio run
esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x0 .pio/build/esp32-s3/firmware.factory.bin

# К готовому .bin
esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x0 /home/oleg/.openclaw/workspace/firmware-backups/firmware-v6.2-captive-html.factory.bin  # если есть
```

**Доступные теги:** `v6.3.2-efuse-mac-le`, `v6.3.1-efuse-mac`, `v6.3-mac-auto-reg`, `v6.2-captive-html`, `v6.1`, `v5`.

---

## 3. БД: HP sensify.db (Sensify Glass)

### 3.1 Бэкапы

| Файл | Размер | Когда | Контент |
|---|---|---|---|
| `sensify.db` | 78 MB | live | Текущая (devices, events, houses) |
| `sensify.db-wal` | 4 MB | live | WAL (текущие транзакции) |
| `sensify.db-shm` | 32 KB | live | SHM (WAL index) |
| `sensify.db.bak.before-zero-out` | 73 MB | 14.07 23:16 | pre-Фаза 2+3 (с мусором, полная история) |
| `sensify.db.bak.2026-07-14` | 77 MB | 14.07 22:57 | pre-Фаза 1 |
| `sensify.db.bak.20260706_070034` | 101 MB | 06.07 07:00 | pre-cleanup (раздутая) |
| `sensify.db.bak.20260706_232000` | 13 MB | 06.07 23:20 | mid-cleanup |

**Чистая БД** (текущая, на 2026-07-17):
- 4 devices (2 живых + 2 мусорных)
- 274 541 events
- 3 houses (Домик 1, Домик 2, ???)

### 3.2 Rollback

```bash
# Pre-Фаза 2+3 (с мусором, но полная история):
cp /home/oleg/room-monitor/sensify.db.bak.before-zero-out \
   /home/oleg/room-monitor/sensify.db
sudo systemctl restart sensify  # если нужно (обычно WAL подхватит)

# Pre-Фаза 1 (ещё больше мусора):
cp /home/oleg/room-monitor/sensify.db.bak.2026-07-14 \
   /home/oleg/room-monitor/sensify.db
```

**⚠️ Перед rollback:**
1. Остановить uvicorn (иначе WAL overwrite).
2. `sudo systemctl stop sensify`
3. `cp backup sensify.db`
4. `sudo systemctl start sensify`

---

## 4. БД: VPS sensify.db (worker_bot + skazka API)

### 4.1 Бэкапы

| Файл | Размер | Когда | Контент |
|---|---|---|---|
| `sensify.db` | 188 KB | live | workers, houses, cleaning_sessions, guest_stays |
| `sensify.db.before-full-clean-20260712-1926` | 143 KB | 12.07 19:26 | pre-cleanup (полная история) |

### 4.2 Rollback

```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
sudo systemctl stop lesnaya-worker-bot lesnaya-api
cp /home/openclaw/lesnaya-skazka-bot/data/sensify.db.before-full-clean-20260712-1926 \
   /home/openclaw/lesnaya-skazka-bot/data/sensify.db
sudo systemctl start lesnaya-worker-bot lesnaya-api
```

---

## 5. UI: Sensify Glass + Skazka

### 5.1 Бэкапы (HP)

| Файл | Размер | Когда | Контент |
|---|---|---|---|
| `dashboard/index.html` | 66 KB | live | Sensify Glass UI (текущая) |
| `dashboard/index.html.bak.2026-07-14-23-32` | 66 KB | 14.07 23:32 | до 3 UI фиксов (confidence 25%, легенда "Уверенность", "Отсутствует") |
| `dashboard/index.html.bak.2026-07-14-23-58` | 66 KB | 14.07 23:58 | до REFRESH_MS=1000 (было 5 сек) |
| `dashboard/index.html.bak` | 9 KB | 01.07 01:13 | legacy |
| `dashboard/skazka/index.html` | 18 KB | live | Skazka dashboard v2 (текущая, 12:15 — «⚠️ ЗАЛИПШИЕ ЗАДАЧИ») |
| `dashboard/skazka/index.html.bak-17.07-tasks-stuck` | 18 KB | 17.07 12:15 (mtime) | до ЗАЛИПШИХ ЗАДАЧ (была «Залипшие уборки») |
| `dashboard/skazka/index.html.bak-16.07-rub-fix-2150` | 16 KB | 16.07 21:51 | до rub fix |
| `dashboard/skazka/index.html.bak-16.07-stuck-cleanings` | 16 KB | 16.07 22:43 | до stuck-cleanings |
| `dashboard/skazka/index.html.bak-16.07-table-1700` | 14 KB | 16.07 16:56 | до table layout |
| `dashboard/skazka/index.html.bak-16.07-tasks-2138` | 16 KB | 16.07 21:38 | до tasks |

### 5.2 Rollback

```bash
# До 3 UI фиксов
cp /home/oleg/room-monitor/dashboard/index.html.bak.2026-07-14-23-32 \
   /home/oleg/room-monitor/dashboard/index.html

# До REFRESH_MS=1000
cp /home/oleg/room-monitor/dashboard/index.html.bak.2026-07-14-23-58 \
   /home/oleg/room-monitor/dashboard/index.html
```

UI обновится сразу (браузер может закэшировать — hard reload Ctrl+Shift+R).

---

## 6. Код: worker_bot.py (VPS)

### 6.1 Бэкапы

| Файл | Когда | Что было до |
|---|---|---|
| `worker_bot.py` (live) | 2026-07-17 (live) | После: `is_active` guard + /reactivate + adm_busy manual_status=busy fix |
| `worker_bot.py.bak-17.07-adm-busy-manual-status` | 2026-07-17 08:31 (mtime) | До adm_busy fix (manual_status не выставлялся) |
| `worker_bot.py.bak-17.07-deact-guard` | 2026-07-17 04:47 (mtime) | До `is_active` guard (только /reactivate, /stuck) |
| `worker_bot.py.bak-17.07-stuck-revert` | 2026-07-17 05:18 (mtime) | До revert /stuck (были и /stuck, и /reactivate) |

> **⚠️ Внимание:** "когда" в этой таблице — **mtime файла на диске**, а не время применения патча. Например, bak-adm-busy создан в 08:31 (до фикса), а сам фикс был применён в 11:33 (по логам). Перед откатом проверять по размеру (`wc -l`) — все 3 bak разного размера.

**История правок (2026-07-17):**
1. 11:33 — bug fix: `_admin_create_active_stay` → `manual_status='busy'` (см. **[04-bot.md](./04-bot.md)** §4.5).
2. 08:30 — добавили `is_active` guard.
3. 08:15 — добавили /reactivate.
4. 07:55 — добавили /stuck (потом revert).

### 6.2 Rollback

```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110

# До измений 17.07
cp /home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py.bak-17.07-deact-guard \
   /home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py
sudo systemctl restart lesnaya-worker-bot
```

### 6.3 Свой backup перед изменениями

```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 \
  "cp /home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py \
        /home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py.bak-\$(date +%Y-%m-%d-%H%M)"

# Потом редактировать
scp -i ~/.ssh/id_ed25519_vps -P 2091 /local/worker_bot.py \
    openclaw@100.108.89.110:/home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 \
  'sudo systemctl restart lesnaya-worker-bot'
```

## 6A. Код: skazka_api.py (VPS)

| Файл | Когда | Что было до |
|---|---|---|
| `skazka_api.py` (live) | 2026-07-17 (live) | После: добавлен `/api/tasks/stuck` |
| `skazka_api.py.bak-17.07-tasks-stuck` | 2026-07-17 09:16 (mtime) | до `/api/tasks/stuck` (только `/api/cleanings/stuck`) |

> **⚠️ Аналогично §6.1:** "когда" = mtime, не время применения. Сам фикс был ~12:14, бэкап сделан ДО фикса в 09:16.

**Rollback:**
```bash
ssh -i /home/oleg/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
cp /home/openclaw/lesnaya-skazka-bot/collector/skazka_api.py.bak-17.07-tasks-stuck \
   /home/openclaw/lesnaya-skazka-bot/collector/skazka_api.py
sudo systemctl restart lesnaya-api
```

## 6B. Код: database.py + events_proxy.py (events-tunnel правки) ⚠️ БЕЗ БЭКАПА

**Что было сделано (17.07 09:00-09:15):**
- HP `room-monitor/collector/database.py` — добавлена функция `get_events_since(room_id, since_ts, limit)`.
- HP `room-monitor/collector/main.py` — добавлен endpoint `GET /api/events/since`.
- VPS `lesnaya-skazka-bot/collector/events_proxy.py` — `fetch_events_from_hp()` переписан под `since`-параметр и `/api/events/since`.

**❌ ПРОБЛЕМА:** Matilda **не сделала backup-файлы** перед правкой. Должны были быть:
- `database.py.bak-2026-07-17-events-since`
- `events_proxy.py.bak-2026-07-17-since`

**Их не существует.** Это нарушение правила §1.1 (перед изменением — backup).

**Что делать, если нужно откатить:**
1. **events_proxy.py на VPS** — нет backup, но изменения минимальны (около 10 строк в `fetch_events_from_hp()`). Откат возможен вручную, если есть сохранённый diff в git-истории `/home/oleg/room-monitor/` (но events_proxy.py **не в git** — это VPS-файл).
2. **database.py + main.py на HP** — в git (`/home/oleg/room-monitor/`). Можно откатить через `git log` + `git show <commit> -- <file>`.

**Урок (записан в `memory/2026-07-17.md` + [07-footguns.md](./07-footguns.md)):** при правках database/main/events_proxy **ВСЕГДА** делать `.bak-<date>-<reason>` ПЕРЕД `write_file`. Лучше медленнее, чем без бэкапа.

---

## 7. Код: Sensify Glass backend (HP)

### 7.1 Бэкапы

**Нет формальных бэкапов**, кроме git-истории в `/home/oleg/room-monitor/`.

**Если нужна точечная копия `database.py`:**
```bash
cp /home/oleg/room-monitor/collector/database.py \
   /home/oleg/room-monitor/collector/database.py.bak-$(date +%Y-%m-%d-%H%M)
```

### 7.2 Что НЕ копировать

- `.venv/` — можно пересоздать из `requirements.txt`.
- `__pycache__/`, `.pytest_cache/` — регенерируется.
- `logs/*.log` — runtime, не код.
- `sensify.db-wal`, `sensify.db-shm` — runtime, не код.

---

## 8. Код: ESP32 firmware

**Источник:** git repo `/home/oleg/projects/ld2410-lesnaya/`.

**Теги (по порядку):**
- `v5` (legacy)
- `v6` (Captive Portal initial)
- `v6.1.0-*` (8 экспериментов, deprecated)
- `v6.2-captive-html` (Captive, без MAC)
- `v6.3-mac-auto-reg` (auto-register, через WiFi.macAddress)
- `v6.3.1-efuse-mac` (eFuse, big-endian баг)
- `v6.3.2-efuse-mac-le` ⭐ текущая

**Rollback:**
```bash
cd /home/oleg/projects/ld2410-lesnaya
git tag                                      # список тегов
git checkout v6.2-captive-html               # переключиться
~/.platformio/penv/bin/pio run
esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x0 .pio/build/esp32-s3/firmware.factory.bin
```

---

## 9. Где что НЕ бэкапится

| Что | Где | Почему |
|---|---|---|
| Tailscale состояние | /var/lib/tailscale/ | Регенерируется при `tailscale up` |
| TLS сертификаты Funnel | Tailscale managed | Авто-renew |
| systemd journal | /var/log/journal/ | Ротация, не долгосрочно |
| WAL (HP) | `sensify.db-wal` | Runtime, не backup |
| OpenClaw workspace | `~/.openclaw/workspace/` | Git-управляемо, но не backup'ится автоматически |
| debtbot данные | `/home/openclaw/.openclaw/state/venv-debtbot/` | **Олега, не наша зона** |

---

## 10. Чек-лист перед изменением

```
[ ] Свой backup с датой
[ ] Проверить, что backup не перезапишет другой (если суффикс одинаковый — добавить -HMM)
[ ] Если меняю БД — backup ОБЯЗАТЕЛЬНО (включая WAL, если меняется схема)
[ ] Если меняю systemd unit — backup + reload daemon (`systemctl daemon-reload`)
[ ] Если меняю код на VPS — `scp` + `systemctl restart`
[ ] Если меняю firmware — проверить SHA после заливки
[ ] После — проверить, что всё работает (smoke test)
[ ] Если не работает — откатить на свой backup
```

---

## 11. Уже удалённый мусор (2026-07-17 08:46)

| Что | Размер | Действие |
|---|---|---|
| `/tmp/cf-new.bin` | 14 MB | ✅ удалено |
| `/tmp/cf-test.bin` | 27 MB | ✅ удалено |
| `/tmp/cf-wget.bin` | 28 MB | ✅ удалено |
| `/tmp/cf-quick.log` | 0 B | ✅ удалено |
| `/home/oleg/bin/cloudflared` | 11 MB | ✅ удалено |
| `devices WHERE id IN (3,4)` | 2 строки | ✅ удалено |
| `events WHERE room_id IN ('test', 'unknown_0', 'node_0') OR source = 'test'` | 7 строк | ✅ удалено |

**Бэкап перед очисткой:** `sensify.db.bak-dead-cleanup-2026-07-17-0846`

---

## 12. См. также

- [02-architecture.md](./02-architecture.md) — где что лежит
- [03-firmware.md](./03-firmware.md) — прошивка
- [04-bot.md](./04-bot.md) — worker_bot
- [05-restart-recovery.md](./05-restart-recovery.md) — restart
- [07-footguns.md](./07-footguns.md) — что не делать
