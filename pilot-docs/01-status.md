# 01 — Статус проекта «Лесная сказка»

> **TL;DR (2026-07-17 13:10 MSK):** Обе платы v6.3.2 streaming live (Node 1 + Node 2 по 60 events/min), Sensify Glass OK, Skazka dashboard OK c секцией «⚠️ ЗАЛИПШИЕ ЗАДАЧИ», worker_bot OK. **3 бага починены за сессию:** events-tunnel + `/api/events/since` (для SensorVerifier), `_admin_create_active_stay` → `manual_status='busy'`, новый `/api/tasks/stuck` endpoint. **Все «залипшие» на момент 13:10 разрулились** (`/api/tasks/stuck` возвращает 0). **Готовы к реальному пилоту с гостем.**

**Compiled by:** Matilda 🦞
**For:** Олег, Игорь, будущие сессии OpenClaw

---

## 🟢 Что работает прямо сейчас

| Подсистема | Статус | Доказательство | Документ |
|---|---|---|---|
| **ESP32 Node 1 (офис, MAC `E0:72:A1:D6:38:B0`)** | ✅ live | 60 events/min, last_seen=now | [02-architecture.md](./02-architecture.md) |
| **ESP32 Node 2 (дом, MAC `44:1B:F6:8D:B2:AC`)** | ✅ live | 60 events/min, last_seen=now | [02-architecture.md](./02-architecture.md) |
| **Sensify Glass UI** | ✅ 200 | `https://desktop-l3gkj27.tail7ed80f.ts.net/` | [02-architecture.md](./02-architecture.md) |
| **Skazka dashboard v2** | ✅ 200 | `https://desktop-l3gkj27.tail7ed80f.ts.net/skazka/` | [02-architecture.md](./02-architecture.md) |
| **Telegram-бот** | ✅ active | polling работает, /start отвечает | [04-bot.md](./04-bot.md) |
| **Admin-меню бота** | ✅ OK | /pending, /reactivate (с 2026-07-17 08:23) | [04-bot.md](./04-bot.md) |
| **events-tunnel HP:8000 → VPS:8500** | ✅ OK (с 09:03) | persistent systemd unit, для SensorVerifier | [05-restart-recovery.md](./05-restart-recovery.md) |
| **`/api/events/since` (без duplicate suppression)** | ✅ OK (с 09:05) | новый endpoint, 330 events / 5 мин через tunnel | [04-bot.md](./04-bot.md) |
| **Skazka: «⚠️ ЗАЛИПШИЕ ЗАДАЧИ» секция** | ✅ OK (с 12:14) | три типа: уборки / выселения / заселения | [04-bot.md](./04-bot.md) |
| **Worker deactivation guard** | ✅ OK | deactivated worker не может /checkin и т.д. | [04-bot.md](./04-bot.md) |
| **Captive Portal `SensWifiSetup`** | ✅ OK | работает при первичной настройке | [11-captive-portal.md](./11-captive-portal.md) |
| **Golden firmware v6.3.2 factory bin** | ✅ проверено | обе платы залиты этим | [03-firmware.md](./03-firmware.md) |
| **ssh-tunnel HP:8010 → VPS:8010** | ✅ OK | `/api/health` отвечает 200 | [05-restart-recovery.md](./05-restart-recovery.md) |

---

## ✅ Что в работе / pending

| # | Задача | ETA | Документ |
|---|---|---|---|
| 1 | Реальный пилот с гостем (заезд → checkin → clean → checkout) | по приезду Игоря | [08-admin-manual.md](./08-admin-manual.md) |
| 2 | Передать горничной бумажку с [09-worker-manual.md](./09-worker-manual.md) | до пилота | [09-worker-manual.md](./09-worker-manual.md) |
| 3 | Решить про PRAGMA persistent в `database.py` (live-фикс применён, но не persistent) | после пилота | [07-footguns.md](./07-footguns.md) |
| 4 | Развернуть OpenClaw gateway на VPS (опционально) | — | [02-architecture.md](./02-architecture.md) |

## ✅ Сделано в cleanup 2026-07-17 08:46

- ✅ Удалён `/tmp/cf-new.bin`, `/tmp/cf-test.bin`, `/tmp/cf-wget.bin`, `/tmp/cf-quick.log` (~70 MB)
- ✅ Удалён `/home/oleg/bin/cloudflared` (11 MB, не используется)
- ✅ Удалены 2 dead device в `sensify.db` (id=3 `test`, id=4 `unknown_0`) + 7 events
- ✅ Бэкап перед очисткой: `sensify.db.bak-dead-cleanup-2026-07-17-0846`

---

## 🔴 Что НЕ работает / отложено

| # | Что | Почему | Когда |
|---|---|---|---|
| 1 | ~~VPS OpenClaw gateway~~ | **НЕ НУЖЕН** — `13-current-architecture.md` ошибочно утверждал, что OpenClaw gateway на VPS. На самом деле его там **никогда не было** (только debtbot + lesnaya + worker_bot). Gateway крутится на **HP** (этот процесс). | — |
| 2 | `/api/houses`, `/api/admin/houses` endpoints | 404. В `04-admin-manual.md` описаны как рабочие, но **реально их нет** (только `/api/today /api/health /api/cleanings/stuck /api/tasks/open /api/events/recent`). | — |
| 3 | `/api/dashboard/houses` | 404. В Sensify Glass есть `/api/dashboard/rooms` (внутренний для UI), но не `houses`. | — |
| 4 | Persisted SQLite PRAGMA | В `database.py` нет `event.listens_for(engine, "connect")`. Live-фикс PRAGMA в Python shell **НЕ PERSISTENT**. После рестарта uvicorn вернутся к дефолтам. | — |

---

## 📊 Live state (на 2026-07-17 05:34 UTC)

### Devices (HP `sensify.db`, после cleanup 2026-07-17 08:46)
| id | node_id | house_name | mac_address | last_seen_at |
|---|---|---|---|---|
| 1 | 1 | Домик 1 | `E0:72:A1:D6:38:B0` | 2026-07-17 05:46:11 |
| 2 | 2 | Домик 2 | `44:1B:F6:8D:B2:AC` | 2026-07-17 05:46:12 |

(Мусорные id=3,4 удалены в cleanup.)

### Houses (VPS `lesnaya-skazka-bot/data/sensify.db`)
| id | name | code | room_id | node_id |
|---|---|---|---|---|
| 1 | Домик 1 | dom1 | r001 | 1 |
| 2 | Домик 2 | dom2 | r002 | 2 |

### Workers (VPS `lesnaya-skazka-bot/data/sensify.db`)
| id | full_name | telegram_id | is_active | is_admin | notes |
|---|---|---|---|---|---|
| 1 | Олег Коновалов | 338690918 | 1 | 1 | Владелец, admin |
| 2 | Иванов Иван | 6455088925 | 1 | 0 | Горничная |

### Events rate (live, последние 60 сек)
| node | room | events/min | last |
|---|---|---|---|
| 1 | Домик 1 | 60 | 2026-07-17 05:30:12.461 |
| 2 | Домик 2 | 60 | 2026-07-17 05:30:11.681 |

### WAL sizes (live, 2026-07-17 08:46 MSK)
| DB | Main file | WAL | Notes |
|---|---|---|---|
| HP `sensify.db` | 78.8 MB | 4.0 MB | Норма, checkpoint OK |
| VPS `sensify.db` | 188 KB | — | Маленькая, не растёт |

---

## 📈 История milestones

### 2026-07-17 (сегодня)
- **12:14 — Skazka: «⚠️ ЗАЛИПШИЕ ЗАДАЧИ»** — новый endpoint `/api/tasks/stuck` (VPS skazka_api.py), HTML перепатчен (HP dashboard/skazka/index.html), три типа в одной таблице: 🛏 заселения, 🚪 выселения, 🧹 уборки. Только просмотр, действия — в боте. Live test (12:18): Cleaning #18 виден. Олег подтвердил: «Работает!!!!» Backups: `skazka_api.py.bak-17.07-tasks-stuck` (mtime 09:16), `index.html.bak-17.07-tasks-stuck` (mtime 12:15). **На 13:10:** `/api/tasks/stuck` возвращает пусто (всё разрулилось).
- **~08:35-08:41 — Bug fix: `_admin_create_active_stay` → `manual_status='busy'`.** Stay #24 (08:23) был создан через adm_busy, но `house.manual_status` остался пустым — воркер не мог сделать `/checkout` (record_check_out блокировал). Fix: 4 строки в `_admin_create_active_stay` перед `s.commit()`. Подтверждение по логу: Stay #25 в 08:41 создан с `manual_status=busy` (сразу после фикса). Stay #24 закрыт через `/pending` в 08:33 (`co_pay=0.0`). **Олег подтвердил:** «Все сработало идеально!!!!» Backup: `worker_bot.py.bak-17.07-adm-busy-manual-status` (mtime 08:31).
- **09:05 — HP API: `/api/events/since` (без duplicate suppression).** Старый `/api/events` для UI давит дубликаты (60 events/min "пустых" → 1), SensorVerifier не мог пройти check_in. Новый endpoint `get_events_since(room_id, since_ts)` в `database.py`, без duplicate suppression, фильтр `ts >= since`. Live test: 330 events в окне 5 мин. **Внимание: правки database.py + events_proxy.py сделаны БЕЗ .bak-файла** (см. **[06-backups.md](./06-backups.md)** §6B).
- **09:03 — events-tunnel `HP:8000 → VPS:8500` поднят через persistent systemd.** Старый `start-events-tunnel.sh` был на deprecated VPS `159.255.37.40`. Новый скрипт `/home/oleg/.config/lesnaya/skazka/start-events-tunnel.sh` v2.0 → Tailscale `100.108.89.110:2091`. Persistent unit `/home/oleg/.config/systemd/user/events-tunnel.service` (Restart=on-failure, RestartSec=30). Verifier `verify_check_in` теперь видит motion events и проходит verification.
- **08:46 — Cleanup: 70 MB tmp + dead devices.** Удалены `/tmp/cf-{new,test,wget}.bin`, `/home/oleg/bin/cloudflared`, 2 dead device в `sensify.db` (id=3,4) + 7 events. Backup: `/home/oleg/room-monitor/sensify.db.bak-dead-cleanup-2026-07-17-0846` (79 MB, mtime 08:46).
- **08:33 — worker_bot: deactivation fix:** добавлен `is_active` guard в `cmd_checkin`, `cmd_checkout`, `cmd_clean`, `cmd_my` + `on_checkin_house` callback. Защита от обхода деактивации. Backup: `worker_bot.py.bak-17.07-deact-guard` (mtime 04:47).
- **08:23 — worker_bot: /reactivate команда:** admin-only, inline-button flow: список → pick → confirm/cancel. В меню добавлена кнопка «✅ Реактивировать работника». Backup: `worker_bot.py.bak-17.07-stuck-revert` (mtime 05:18).
- **08:18 — worker_bot: /stuck revert:** Олег передумал, вернули `/pending` (которое уже покрывает «зависшие»). `/stuck` и его кнопка удалены.
- **08:11 — Олег подтвердил:** «Гениально! Все работают как часы!»
- **07:55 — SomaAI `5d-twenty-eighth` (другой проект, не sensify):** commit `f8fff62`, push ✅. См. `MEMORY.md`.

### 2026-07-16
- **16:00-22:55 — Skazka dashboard v2:** 4 бэкапа `dashboard/skazka/index.html.bak-16.07-...`. Добавлены stuck-cleanings, table layout, tasks, rub fix.
- **12:00-17:00 — SomaAI 5d-twenty-seventh (другой проект):** `computeFlag(value:reference:name:)`, trace patterns, parseValueRange. См. `MEMORY.md`.
- **(no sensify changes on HP/VPS)**

### 2026-07-15
- **22:18 — Домик 2 (дом) залит factory bin:** `firmware-v6.3.2-efuse-mac-le.factory.bin`, MAC `44:1B:F6:8D:B2:AC`. Captive Portal поднялся сразу.
- **11:09 — Офис-тест Домик 1:** Олег взял плату в офис, Captive поднялся сразу, Sensify Glass показывает корректно, MAC auto-register работает.
- **Корневая причина вчерашнего boot loop найдена:** mismatch partition table (старая `0x20000` vs новая `0x10000`). **Phy_init НЕ был причиной** (Домик 1 работает БЕЗ phy_init, подтверждено).
- **Правильный фикс:** `esptool write_flash 0x0 firmware.factory.bin` ОДНОЙ командой. Невозможно ошибиться с адресами.

### 2026-07-14
- **23:33 — UI Fix 4: REFRESH_MS = 5000 → 1000.** UI обновляется раз в секунду.
- **23:20 — DB Фаза 2+3 cleanup:** очищены devices/events/houses, бэкенд авто-регистрирует платы по MAC.
- **22:30 — Sensify Glass UI 3 фикса:** confidence = max energy, "Отсутствует" по правильной логике, убрана легенда "Уверенность".
- **21:28 — v6.3.1 (efuse-mac):** `ESP.getEfuseMac()` вместо `WiFi.macAddress()`.
- **21:49 — v6.3.2 (efuse-mac-le):** fix MAC byte order, тег `v6.3.2-efuse-mac-le`, SHA `f529f7e4…`.
- **15:30 — VPS реинсталл завершён (см. 09-post-vps-reinstall-2026-07-12.md для истории):** Ubuntu 24.04, user `openclaw`, port 2091, Tailscale 100.108.89.110.

### 2026-07-13
- **15:36 — skazka-tunnel-smart.sh v2.0:** SSH-туннель HP:8010 → VPS:8010 с flock, health check, exponential backoff, 5-мин предохранитель.
- **22:30 — Skazka API initial deploy** на VPS:8010.
- **19:36 — v6.1.0-mac-register.bin:** первый билд с MAC register. **Потом deprecated** в пользу v6.3.x.

### 2026-07-12
- **15:48 — `00-LESNAYA-SKAZKA-ARCH.md` v4.0:** comprehensive doc (pre-VPS reinstall).
- **12:00-18:00 — VPS реинсталл:** см. `09-post-vps-reinstall-2026-07-12.md`.

### 2026-07-07 и ранее
- **12:00 — Реинсталл всех сервисов после экспериментов.**
- **12:00 (07.07) — Sensify Chat Stats pipeline STABLE** (вне scope sensify, но полезно знать что чат-статс крутятся).
- **12:00-15:00 (07.07) — CortexMesh posts (для памяти агентов).**
- **22:00 (06.07) — Планирование пилота:** 4 фазы (sensify_product_roadmap.md).

### 2026-06-21..26
- Стартовая фаза: GPIO mapping, baud sweep, hardware validation. См. `SENS_PLAN.md`.
- **Вывод:** без phy_init boot loop. **Это была неверная гипотеза** (см. 15.07 — реальная причина mismatch partition table).

---

## 🎓 Главные уроки (TL;DR версия — полный список в [07-footguns.md](./07-footguns.md))

1. **`ESP.getEfuseMac()` в LE → canonical `XX:XX:XX:XX:XX:XX`** через `>>0,8,16,24,32,40` байтовые сдвиги. **НЕ** `WiFi.macAddress()` (пустая строка до `WiFi.begin()`).
2. **MAC = GUID платы.** Бэкенд auto-register по MAC, node_id = MAX+1 для новых.
3. **Factory bin (один файл) → `0x0` ОДНОЙ командой.** Не собирать адреса вручную.
4. **Тоннель HP:8010 → VPS:8010 через SSH, не через Funnel для skazka API** (нужен local forward, чтобы прокси `/skazka/api/*` работал).
5. **Worker deactivation guard в КАЖДОЙ команде + callback**, не только в `/start`.
6. **SQLite PRAGMA — не persistent** без `event.listens_for(engine, "connect")`.
7. **Tailscale Funnel** для Sensify Glass (public), но **SSH local forward** для skazka API (private).
8. **fail2ban на VPS** банит IP на 1 час после 5 неудачных SSH. **Не спамить** пароль.

---

**Next:** Реальный пилот с гостем (по приезду Игоря). Потом — расширение на другие домики.
