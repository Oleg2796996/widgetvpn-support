# 00 — ИНДЕКС проекта «Лесная сказка» (Sensify Pilot)

> **TL;DR:** Sensify pilot «Лесная сказка» — система мониторинга присутствия в арендных домиках через микроволновый радар (LD2410C) на ESP32-S3. Данные идут в Sensify Glass dashboard и Telegram-бот housekeeping. **1 board на офисе + 1 board дома, обе streaming live, бот отзывается.**

**Snapshot:** 2026-07-17 05:34 UTC (08:34 MSK)
**For:** Олег (локально) + Matilda (в новой сессии OpenClaw)
**Кто пишет:** Matilda 🦞

---

## 🗺 Карта документации

| Файл | Что внутри | Когда читать |
|---|---|---|
| **[01-status.md](./01-status.md)** | TL;DR + текущий статус + история milestones | **Первым делом в новой сессии** |
| **[02-architecture.md](./02-architecture.md)** | HP ↔ VPS ↔ Telegram ↔ ESP32: полная схема, что где крутится, что на каких портах | Когда непонятно, кто за что отвечает |
| **[03-firmware.md](./03-firmware.md)** | Прошивка ESP32-S3: golden build v6.3.2, partition table, как прошивать, footguns | Перед прошивкой / при boot loop |
| **[04-bot.md](./04-bot.md)** | worker_bot (Telegram): архитектура, команды, ops, бэкапы, сервис | При проблемах с ботом / добавлении команд |
| **[05-restart-recovery.md](./05-restart-recovery.md)** | Что делать при падении HP, VPS, usbipd, Tailscale | **Когда что-то отвалилось** |
| **[06-backups.md](./06-backups.md)** | Где backup'ы, как восстановить firmware/БД/UI | Перед любым изменением / для rollback |
| **[07-footguns.md](./07-footguns.md)** | Грабли и уроки, чтобы не наступить снова | Периодически, чтобы не забыть |
| **[08-admin-manual.md](./08-admin-manual.md)** | Инструкция для админа (Игорь/Олег): команды, типовые ситуации | Когда Игорь/Олег забыл команду |
| **[09-worker-manual.md](./09-worker-manual.md)** | Инструкция для горничной: checkin/clean/checkout | Передать горничной бумажкой |
| **[10-electric-tz.md](./10-electric-tz.md)** | ТЗ электрика: где что подключать | Для электрика на офис/дом |
| **[11-captive-portal.md](./11-captive-portal.md)** | Captive Portal на плате: как настраивать WiFi | При первичной настройке / смене WiFi |

> **Конвенция имен:** `NN-имя.md`, `NN` = 00..11. Старые файлы (`00-LESNAYA-SKAZKA-ARCH.md`, `09-architecture-mac-as-guid.md`, `09-post-vps-reinstall.md`, `10-PROJECT-REFERENCE.md`, `11-flash-golden-firmware.md`, `12-hp-reboot-protocol.md`, `13-current-architecture.md`, `ld2410-lesnaya-golden-build-v6.1.md`) — **legacy, не удалены**. Можно смотреть для истории, но новые доки в `00-11` — канон.

---

## 🎯 Что это за проект

**«Лесная сказка» (Sensify Pilot)** — система мониторинга присутствия в арендных домиках глэмпинга через микроволновый радар LD2410C. ESP32-S3 платы в каждом домике детектят движение/неподвижность/дистанцию, шлют данные в Sensify Glass (UI владельца) + Telegram-бот для housekeeping.

**Сейчас в проде:**
- 2 платы v6.3.2 streaming live (Домик 1 = офис, Домик 2 = дом).
- Sensify Glass dashboard на `https://desktop-l3gkj27.tail7ed80f.ts.net/` (Sensify) + `/skazka/` (Лесная Сказка v2).
- Telegram-бот `@WorkerControlSAI_bot` на VPS, polling, отвечает на `/start /checkin /clean /checkout /pending /reactivate` + админ-команды.
- 2 worker'а в БД: Олег (admin) + Иванов (worker).
- 1.0 Hz POST от плат, латентность Funnel ~500ms, UI обновляется раз в секунду.

**Следующий шаг:** реальный гость (заезд → checkin → clean → checkout), потом вторая плата в прод (Домик 2 уже прошит, но ещё не в режиме "реальный гость").

---

## 🏗 Архитектура в одном абзаце

```
ESP32-S3 (LD2410C)              HP (WSL Ubuntu)                 VPS (Frankfurt)
192.168.1.146/147               172.23.18.163                    2.27.1.2:2091
                                Tailscale: 100.92.49.28          Tailscale: 100.108.89.110
  └─ POST /ingest  ─► Tailscale Funnel ─► uvicorn :8000 ─► SQLite (devices/events)
                          https://desktop-l3gkj27.tail7ed80f.ts.net
                          
                                HP :8000 (Sensify Glass)         VPS :8010 (skazka_api)
                                └─ /skazka/api/* proxy ─► SSH-tunnel :8010 ─► uvicorn :8010 (FastAPI)
                                                                                └─ SQLite (workers/houses/sessions)
                                
                                ─                                  VPS: Telegram polling
                                                                   worker_bot → @WorkerControlSAI_bot → admins
```

**Кто за что отвечает (в одно предложение):**
- **HP** — Sensify Glass UI (devices/events для владельца) + reverse proxy для VPS.
- **VPS** — skazka API + worker bot + БД воркеров/уборок (для housekeeping через Telegram).

Подробно — **[02-architecture.md](./02-architecture.md)**.

---

## 🔑 Главные пути (одной таблицей)

| Что | Где | Хост |
|---|---|---|
| **Документация (этот файл)** | `/home/oleg/.openclaw/workspace/pilot-docs/` | HP/WSL |
| **Прошивка исходники** | `/home/oleg/projects/ld2410-lesnaya/` (git) | HP/WSL |
| **Прошивка бэкапы (bin)** | `/home/oleg/.openclaw/workspace/firmware-backups/` | HP/WSL |
| **Sensify Glass backend** | `/home/oleg/room-monitor/` | HP/WSL |
| **Sensify Glass UI** | `/home/oleg/room-monitor/dashboard/index.html` | HP/WSL |
| **Skazka dashboard UI** | `/home/oleg/room-monitor/dashboard/skazka/index.html` | HP/WSL |
| **Sensify БД (devices/events)** | `/home/oleg/room-monitor/sensify.db` (78 MB, WAL 4 MB) | HP/WSL |
| **skazka_api + worker_bot код** | `/home/openclaw/lesnaya-skazka-bot/collector/` | VPS |
| **skazka БД (workers/houses/sessions)** | `/home/openclaw/lesnaya-skazka-bot/data/sensify.db` (188 KB) | VPS |
| **worker_bot service** | `/etc/systemd/system/lesnaya-worker-bot.service` | VPS |
| **skazka_api service** | `/etc/systemd/system/lesnaya-api.service` | VPS |
| **Дневник сессий** | `/home/oleg/.openclaw/workspace/memory/YYYY-MM-DD.md` | HP/WSL |
| **Долговременная память** | `/home/oleg/.openclaw/workspace/MEMORY.md` | HP/WSL |
| **План пилота** | `/home/oleg/.openclaw/workspace/SENS_PLAN.md` | HP/WSL |

**Public URLs:**
- `https://desktop-l3gkj27.tail7ed80f.ts.net/` — Sensify Glass (для владельца)
- `https://desktop-l3gkj27.tail7ed80f.ts.net/skazka/` — Лесная Сказка v2 (для Игоря)

**SSH:**
- HP → VPS (Tailscale): `ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110`
- HP → VPS (public): `ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@2.27.1.2` (бывают MaxStartups проблемы)

---

## 🚀 За 30 секунд: что сейчас работает

```bash
# HP: статусы сервисов
systemctl --user is-active sensify                  # Sensify Glass uvicorn :8000
systemctl --user is-active skazka-tunnel            # SSH-tunnel :8010 → VPS:8010
systemctl --user is-active sensify-tunnel           # localtunnel (legacy, не критично)

# HP: проверить events/мин
cd /home/oleg/room-monitor && source .venv/bin/activate
python3 -c "import sqlite3; c=sqlite3.connect('sensify.db'); print(c.execute('SELECT node_id, COUNT(*) FROM events WHERE ts > datetime(\"now\", \"-1 minutes\") GROUP BY node_id').fetchall())"

# VPS: статусы сервисов
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 'sudo systemctl is-active lesnaya-api lesnaya-worker-bot'

# VPS: последние 30 строк лога бота
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 'tail -n 30 /home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log'

# Публичный smoke test
curl -sI -m 5 "https://desktop-l3gkj27.tail7ed80f.ts.net/" | head -1            # 200 (Sensify)
curl -sI -m 5 "https://desktop-l3gkj27.tail7ed80f.ts.net/skazka/" | head -1     # 200 (Skazka)
curl -s  -m 5 "https://desktop-l3gkj27.tail7ed80f.ts.net/skazka/api/health"     # 200 OK
```

**Ожидаемый результат на 2026-07-17:**
- Sensify: 200, Node 1 + Node 2 по 60 events/min.
- Skazka dashboard: 200, KPI показывает 0 (новый день, ещё нет операций).
- worker_bot: `active`, в логах `Update id=...`.

---

## 🗂 История (TL;DR)

| Дата | Что | Артефакт |
|---|---|---|
| 2026-06-21 | Старт: GPIO mapping (TX=18, RX=17) | `SENS_PLAN.md` |
| 2026-06-26 | Baud sweep → 0 bytes, hardware problem | `SENS_PLAN.md` |
| 2026-07-12 | Реинсталл VPS (новая Ubuntu 24.04) | `09-post-vps-reinstall-2026-07-12.md` |
| 2026-07-13 | Captive Portal v6.1.0 → работает на офисе | `ld2410-lesnaya-golden-build-v6.1.md` |
| 2026-07-14 | `ESP.getEfuseMac()` вместо `WiFi.macAddress()` (v6.3.1 → v6.3.2) | `09-architecture-mac-as-guid.md` |
| 2026-07-14 | Очистка БД (devices/events/houses) → 0 мусора | `13-current-architecture.md` |
| 2026-07-14 | UI 3 бага исправлены (confidence, отсутствует, REFRESH_MS=1000) | `10-PROJECT-REFERENCE.md` |
| 2026-07-15 | Офис-тест Домик 1: Captive + Sensify ✅ | `01-status.md` |
| 2026-07-15 | **Домик 2 factory bin подход** (15.07 22:18, done ✅) | `11-flash-golden-firmware.md` |
| 2026-07-16 | `5d-twenty-seventh` SomaAI (другой проект, не sensify) | (вне scope) |
| 2026-07-17 | worker_bot: добавлен `/reactivate`, guard `is_active` | `04-bot.md` |

Подробная история — **[01-status.md](./01-status.md)**.

---

## 🔐 Доступы (для Matilda)

| Хост | IP | User | SSH | Где живёт |
|---|---|---|---|---|
| **HP/WSL** | `172.23.18.163` (Tailscale `100.92.49.28`) | `oleg` | local | Рабочая станция Олега (Windows + WSL) |
| **VPS Олега** | `2.27.1.2:2091` (Tailscale `100.108.89.110:22`) | `openclaw` | key `id_ed25519_vps` | Frankfurt, hshp.network (Hetzner), AS210546 |

**Пароль VPS (fallback):** `78593042` (актуален с 14.07.2026)
**Ключ Matilda:** `~/.ssh/id_ed25519_matilda` (pubkey на VPS, comment `matilda@hp`)
**Ключ Олега:** `~/.ssh/id_ed25519_vps` (pubkey на VPS, comment `openclaw-vps-sensify`)

> **⛔ НЕ ТРОГАТЬ:**
> - **VPS `159.255.37.40`** — старый prod другого клиента, **НЕ ИСПОЛЬЗУЕТСЯ** с 16.07.2026.
> - **`/home/openclaw/.openclaw/state/venv-debtbot/`** — debtbot Олега, **НЕ ТРОГАТЬ**.
> - **Никакие пароли/ключи в MEMORY.md**, только факт существования.

---

## 📞 Контакты

- **Олег** = `telegram_id=338690918`, username `o_konovalov`, MacBook + HP/WSL.
- **Игорь** = владелец глэмпинга, отдельного Telegram-доступа пока нет (для v2 дашборда — без бота).
- **Горничная (Иванов Иван)** = `telegram_id=6455088925`, worker (не admin) в VPS-БД.

---

## ✅ С чего начать (для Matilda в новой сессии)

1. **`01-status.md`** — прочитать 1-ю секцию "TL;DR" + последний milestone.
2. **`HEARTBEAT.md`** — проверить, нет ли открытых задач.
3. **`memory/YYYY-MM-DD.md`** (сегодня + вчера) — что делали вчера/сегодня.
4. **`02-architecture.md`** — если непонятно, "где что крутится".
5. **`05-restart-recovery.md`** — если что-то упало.

---

**Compiled by:** Matilda 🦞, 2026-07-17 05:34 UTC
**For:** Олег + будущие сессии OpenClaw
**Next:** Реальный пилот с гостем (по приезду Игоря)
