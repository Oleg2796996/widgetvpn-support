# 04 — Telegram-бот worker_bot

> **TL;DR:** Бот `@WorkerControlSAI_bot` (id `8852607463`) polling'ит Telegram API с VPS, обрабатывает команды горничной (checkin/clean/checkout) и админа (pending/reactivate). Код = `/home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py` (71 KB), сервис `lesnaya-worker-bot.service`.

**Snapshot:** 2026-07-17 05:34 UTC
**Compiled by:** Matilda 🦞

---

## 1. Краткое

| Параметр | Значение |
|---|---|
| **Username** | `@WorkerControlSAI_bot` |
| **Bot ID** | `8852607463` |
| **Токен** | в env (НЕ в git, НЕ в этой доке — см. secrets в MEMORY.md) |
| **Где крутится** | VPS, systemd `lesnaya-worker-bot.service` |
| **Код** | `/home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py` |
| **БД** | `/home/openclaw/lesnaya-skazka-bot/data/sensify.db` (188 KB) |
| **Лог** | `/home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log` |
| **Venv** | `/home/openclaw/lesnaya-skazka-bot/venv/bin/python` (Python 3.12) |
| **Framework** | aiogram 2.x |
| **Polling** | long-poll, ~3 sec |
| **Handlers** | `/start /help /my /checkin /checkout /clean /pending /admin_houses /addworker /delworker /reactivate /add_admin` |
| **Owner** | telegram_id `338690918` (Олег, admin) |
| **Worker** | telegram_id `6455088925` (Иванов Иван, NOT admin) |

---

## 2. Архитектура (high-level)

```
Telegram API
   │ (long-polling, ~3 sec)
   ▼
VPS: worker_bot.py (aiogram 2.x)
   ├─ Dispatcher
   │   ├─ command handlers (/start /checkin /...)
   │   ├─ callback query handlers (inline buttons)
   │   ├─ state machine (FSMContext для multi-step)
   │   └─ middleware (auth check, admin check)
   ├─ Database access (SQLAlchemy SessionLocal)
   │   └─ /home/openclaw/lesnaya-skazka-bot/data/sensify.db
   └─ Outgoing: notify_admins(), notify_owner()
```

**Кто polling'ит:** **ТОЛЬКО worker_bot на VPS.** **НЕ** добавлять второй polling (409 Conflict).

---

## 3. Команды

### 3.1 Для всех (worker + admin)

| Команда | Что делает | Guards |
|---|---|---|
| `/start` | Регистрация/приветствие | `is_active` guard (2026-07-17) |
| `/help` | Список команд | `is_active` guard |
| `/my` | Моя статистика (заселения/уборки) | `is_active` guard |
| `/checkin` | Заселить гостя (выбор домика) | `is_active` guard + admin? нет, любой |
| `/checkout` | Выселить гостя (выбор домика) | `is_active` guard |
| `/clean` | Запустить уборку (выбор задачи) | `is_active` guard |

### 3.2 Только для админа

| Команда | Что делает | Menu button |
|---|---|---|
| `/pending` | Зависшие операции (не подтверждены датчиком > 5 мин) | ⏳ Завершить вручную |
| `/reactivate` | Реактивировать деактивированного воркера | ✅ Реактивировать работника |
| `/admin_houses` | Все домики + кнопки | (нет в меню) |
| `/addworker` | Добавить нового воркера | (нет в меню) |
| `/delworker` | Деактивировать воркера | (нет в меню) |
| `/add_admin` | Добавить нового админа | (нет в меню) |

**Admin check:** функция `_is_admin(telegram_id)` — возвращает `True` если в БД `workers.is_admin=1`.

### 3.3 Меню команд (BotCommand)

Команды показываются как кнопки в Telegram UI. Конфиг — в `worker_bot.py` (секция `set_my_commands`):

```
[BotCommand(command="start", description="🚀 Запуск/регистрация"),
 BotCommand(command="help", description="❓ Помощь"),
 BotCommand(command="my", description="👤 Моя статистика"),
 BotCommand(command="checkin", description="🛎 Заселить гостя"),
 BotCommand(command="checkout", description="🚪 Выселить гостя"),
 BotCommand(command="clean", description="🧹 Уборка"),
 BotCommand(command="pending", description="⏳ Завершить вручную"),
 BotCommand(command="reactivate", description="✅ Реактивировать работника")]
```

> ⚠️ ВАЖНО: `/stuck` и его кнопка **удалены 2026-07-17 08:18** (revert по просьбе Олега — `/pending` уже покрывает).

---

## 4. Главные flow

### 4.1 `/checkin` (заселение)

```
[worker /checkin]
  └─ /checkin handler
       ├─ is_active guard (если деактивирован → "🚫 Доступ приостановлен")
       ├─ Worker model: SELECT * FROM workers WHERE telegram_id = ?
       ├─ Inline buttons: [Домик 1, Домик 2]
       └─ on_checkin_house callback
            ├─ is_active guard (в callback тоже!)
            ├─ SensorVerifier: ждём подтверждения от датчика
            ├─ INSERT INTO guest_stays (status=pending_check)
            └─ Notify owner (если не Олег) + admins
```

**SensorVerifier (логика верификации, обновлено 17.07 09:05):**
- Запрашивает events с HP через **reverse-SSH-tunnel** `127.0.0.1:8500` на VPS (см. **[02-architecture.md](./02-architecture.md)** §4.5).
- Использует **новый endpoint** `GET /api/events/since?room_id=<name>&since=<ISO>` — **без duplicate suppression** (старый `/api/events` давит одинаковые подряд, и для SensorVerifier это порча данных: 60 одинаковых "пустых" events/min превращаются в 1).
- Для `verify_check_in` (заселение): требует **≥3 motion events** в окне 5 мин (`min_motion_events: int = 3`).
- Для `verify_check_out` (выселение): требует **motion == 0** в окне 4.5 мин (`max_motion_events: int = 0`) — «тишина = выехали».
- Если окно verification истекло и verifier не смог — `status=pending_check`, попадает в `/pending` и в дашборд «ЗАЛИПШИЕ ЗАДАЧИ».

### 4.2 `/clean` (уборка)

```
[worker /clean]
  └─ /clean handler
       ├─ is_active guard
       ├─ Inline buttons: [Домик 1, Домик 2, ...]
       └─ on_clean_house callback
            ├─ SELECT * FROM cleaning_sessions WHERE house_id = ? AND status = 'unfinished'
            ├─ Inline buttons: [Готово уборка #N, ...]
            └─ on_clean_done callback
                 ├─ SensorVerifier: проверить что датчик увидел уборку (motion + presence)
                 └─ UPDATE status='verified', начислить оплату
```

### 4.3 `/reactivate` (admin, добавлено 2026-07-17)

```
[admin /reactivate]
  └─ cmd_reactivate
       ├─ _is_admin() check
       ├─ SELECT * FROM workers WHERE is_active=0
       └─ Inline buttons: [Иванов Иван (deactivated 17.07), ...]
            └─ on_reactivate_pick callback
                 ├─ Inline buttons: [✅ Да, реактивировать, ❌ Отмена]
                 └─ on_reactivate_confirm callback
                      ├─ UPDATE workers SET is_active=1, deactivated_at=NULL, deactivated_by=NULL, deactivation_reason=NULL
                      ├─ Notify worker (если != owner)
                      └─ Answer: "✅ Работник реактивирован"
                      └─ on_reactivate_cancel → close
```

**Что НЕ делает:** не меняет `is_admin`, не трогает `telegram_id`, не шлёт ссылку-приглашение.

### 4.4 `/pending` (admin)

```
[admin /pending]
  └─ cmd_pending
       ├─ SELECT * FROM guest_stays WHERE status='pending_check' AND created_at < now - 5 min
       ├─ SELECT * FROM cleaning_sessions WHERE status IN ('unfinished', 'no_data') AND created_at < now - 5 min
       └─ Inline buttons per stuck item: [✅ Подтвердить, ❌ Отклонить, 📋 Детали]
```

### 4.5 `adm_busy` (admin, фикс 2026-07-17 11:33) ✨

**Кнопка «🔴 Занять Домик X»** в админ-меню — создаёт Stay напрямую с `check_in_verified=True` (без датчика, для ручного заселения).

**Баг (до 17.07 11:33):** `_admin_create_active_stay()` создавал Stay, но **не выставлял** `house.manual_status='busy'` (оставался `'free'` от прошлого закрытия). `record_check_out` блокировал с ошибкой «помечен как СВОБОДНЫЙ — нечего выселять».

**Фикс (4 строки в `_admin_create_active_stay`, после `s.add(new_stay)`, до `s.commit()`):**
```python
house.manual_status = "busy"
house.manual_status_at = now
house.manual_status_set_by = admin.id
house.manual_status_reason = f"Stay #{new_stay.id} opened by admin via adm_busy"
```

**Зеркальная проверка:** путь «pending stay → adm_busy» (worker открыл stay, админ потом нажал «занять» — stay уже active) **уже правильно** выставляет `manual_status='busy'` (worker_bot.py:1393-1394). Баг был только в path «нет pending stay → создаём новый».

**Backup:** `worker_bot.py.bak-17.07-adm-busy-manual-status` (на VPS).

**Урок:** `house.manual_status` и `guest_stays.status` — два независимых state-machine, легко рассогласовать. Правило: **при любом создании/закрытии Stay — синхронизировать `manual_status`**. Проверить при будущих изменениях.

**Stay #24** (создан 08:23 до фикса) был закрыт через `/pending` в 08:33 (`co_pay=0.0` — потому что воркер не мог сделать `/checkout` сам). Stay #25 (создан 08:41 уже с `manual_status='busy'`) тоже закрыт через `/pending`, но воркеру зачислили `co_pay=100.0` — что подтверждает работу фикса.

### 4.6 `ЗАЛИПШИЕ ЗАДАЧИ` (дашборд, добавлено 2026-07-17 12:14) ✨

**Endpoint (VPS, skazka_api.py):** `GET /api/tasks/stuck` — три секции:
- `stuck_checkins`: GuestStay `status='pending_check'` + `check_in_verified=0` + возраст > 5 мин.
- `stuck_checkouts`: GuestStay `status='pending_check'` + `check_out_verified=0` + возраст > 5 мин.
- `stuck_cleanings`: CleaningSession `in_progress`/`verified_start` ИЛИ `completed` + `anomaly_flags_json LIKE '%no_data%'`.

**HTML (HP, dashboard/skazka/index.html):** секция «⚠️ ЗАЛИПШИЕ ЗАДАЧИ» (бывшая «Залипшие уборки»). Одна таблица с колонкой «Тип» (🛏 Заселение / 🚪 Выселение / 🧹 Уборка). При `counts.total=0` — секция скрывается.

**Только просмотр** (по решению Олега). Действия — в боте `/pending` (кнопка «🔧 Решить в /pending» в заголовке секции).

**Backups:** `skazka_api.py.bak-17.07-tasks-stuck`, `index.html.bak-17.07-tasks-stuck`.

**Live test (17.07 12:18 snapshot, через `https://desktop-l3gkj27.tail7ed80f.ts.net/skazka/api/tasks/stuck`):** Cleaning #18 (Домик 1, no_data) виден. Stay #21 (manually_closed) **НЕ виден** (правильно: админ уже разобрал). **На 13:10** — `counts.total=0` (Cleaning #18 закрыт/подтверждён, всё разрулилось).

---

## 5. Guards (защита от обхода)

### 5.1 `is_active` guard (добавлен 2026-07-17)

**Проблема:** деактивированный воркер мог продолжать использовать `/checkin` и другие команды (старый сеанс Telegram, открытое меню).

**Фикс:** добавлен guard в:
- `cmd_checkin` (после `if not worker: ...`)
- `cmd_checkout`
- `cmd_clean`
- `cmd_my`
- `on_checkin_house` (callback)

```python
# Matilda fix 2026-07-17: деактивированный воркер не может /<cmd>.
if not worker.is_active:
    await message.answer(
        "🚫 <b>Ваш доступ к боту приостановлен.</b>\n\n"
        "Свяжитесь с администратором для восстановления."
    )
    return
```

**Backups:** `worker_bot.py.bak-17.07-deact-guard` (на VPS, до изменений).

### 5.2 Admin guard

```python
async def _is_admin(telegram_id: int) -> bool:
    with SessionLocal() as s:
        w = s.query(Worker).filter_by(telegram_id=telegram_id).first()
        return bool(w and w.is_admin)
```

**Важно:** в `Worker` модели — отдельный флаг `is_admin`, **не** через `telegram_id == 338690918` (owner — тоже не исключение, если `is_admin=0`).

### 5.3 Notify owner skip

```python
async def notify_owner(text: str):
    """Шлёт owner'у (338690918), но НЕ если он же и есть отправитель."""
    if current_user.telegram_id == 338690918:
        return  # owner = sender, не спамим самим себе
    await bot.send_message(338690918, text)
```

---

## 6. Сервис (systemd)

**Файл:** `/etc/systemd/system/lesnaya-worker-bot.service`

```ini
[Unit]
Description=Lesnaya Skazka worker_bot (Telegram)
After=network-online.target
Wants=network-online.target
StartLimitBurst=3
StartLimitIntervalSec=60

[Service]
Type=simple
User=openclaw
Group=openclaw
WorkingDirectory=/home/openclaw/lesnaya-skazka-bot
ExecStart=/home/openclaw/lesnaya-skazka-bot/venv/bin/python -m collector.worker_bot
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Управление:**
```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
sudo systemctl status lesnaya-worker-bot
sudo systemctl restart lesnaya-worker-bot
sudo journalctl -u lesnaya-worker-bot -n 50 -f
tail -n 50 /home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log
```

---

## 7. Типичные проблемы

### 7.1 "Request timeout error" к api.telegram.org

**Симптом:** systemd restart loop, в логе:
```
TelegramNetworkError: Request timeout error
```

**Причина:** VPS теряет связь с Telegram API (бывает после долгого uptime).

**Фикс (2026-07-17 04:36):** ребут VPS восстановил связь.

**Проверка:**
```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
curl -m 5 -sI https://api.telegram.org/ | head -1   # должен быть 200
# Если timeout/fail:
ping 8.8.8.8  # есть ли вообще интернет
sudo systemctl restart lesnaya-worker-bot
```

### 7.2 409 Conflict: terminated by other getUpdates request

**Причина:** кто-то ещё polling'ит того же бота (второй процесс, второй VPS, тестовая среда).

**Проверка:**
```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
ps -ef | grep worker_bot
# Должен быть ОДИН процесс
```

### 7.3 Длинные логи

`worker_bot.log` растёт. Ротация — **НЕ** настроена (пока). Регулярно:
```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 \
  '> /home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log && sudo systemctl restart lesnaya-worker-bot'
```

### 7.4 БД locked (SQLite)

`/home/openclaw/lesnaya-skazka-bot/data/sensify.db` иногда locked. **Не** править руками во время polling'а.

---

## 8. БД (VPS `lesnaya-skazka-bot/data/sensify.db`)

**Таблицы:**
- `owners` (1 строка, Олег)
- `workers` (2 строки: Олег admin + Иванов worker)
- `houses` (2 строки: Домик 1, Домик 2)
- `rooms` (для router'а, сейчас пустая)
- `tasks` (задачи на уборку)
- `cleaning_sessions` (сессии уборок)
- `guest_stays` (заезды/выезды)

**Backup:**
- `data/sensify.db.before-full-clean-20260712-1926` (143 KB) — pre-cleanup.

**Схема workers (ключевые поля):**
```sql
CREATE TABLE workers (
  id INTEGER PRIMARY KEY,
  owner_id INTEGER,
  full_name VARCHAR(128),
  short_name VARCHAR(64),
  telegram_id INTEGER UNIQUE,
  phone VARCHAR(32),
  can_check_in BOOLEAN,
  can_clean BOOLEAN,
  is_active BOOLEAN,    -- ⭐ 2026-07-17: блокирует команды
  is_admin BOOLEAN,
  total_cleanings INTEGER,
  total_verified_min INTEGER,
  last_active_at DATETIME,
  notes VARCHAR(512),
  created_at DATETIME,
  deactivated_at DATETIME,        -- ⭐
  deactivated_by INTEGER REFERENCES workers(id),  -- ⭐
  deactivation_reason VARCHAR(256)  -- ⭐
);
```

---

## 9. Recovery

### 9.1 Бот упал, не поднимается

```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
sudo systemctl status lesnaya-worker-bot    # смотреть status
sudo journalctl -u lesnaya-worker-bot -n 100 --no-pager | tail -50
# Скорее всего, network issue или битый .py
```

### 9.2 Нужен полный откат кода

```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
# Восстановить из backup
cp /home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py.bak-17.07-deact-guard \
   /home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py
sudo systemctl restart lesnaya-worker-bot
```

### 9.3 Очистить БД и пересоздать воркеров

```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
# Создать Олега как admin
sqlite3 /home/openclaw/lesnaya-skazka-bot/data/sensify.db <<'SQL'
DELETE FROM workers;
INSERT INTO workers (owner_id, full_name, short_name, telegram_id, is_active, is_admin, created_at)
VALUES (1, 'Олег Коновалов', 'Олег', 338690918, 1, 1, datetime('now'));
INSERT INTO workers (owner_id, full_name, short_name, telegram_id, is_active, is_admin, created_at)
VALUES (1, 'Иванов Иван', 'Иванов', 6455088925, 1, 0, datetime('now'));
SQL
```

---

## 10. Backups кода

| Файл | Описание | Когда |
|---|---|---|
| `worker_bot.py.bak-17.07-deact-guard` | До добавления `is_active` guard | 2026-07-17 08:30 |
| `worker_bot.py.bak-17.07-stuck-revert` | До revert `/stuck` | 2026-07-17 08:15 |

**Создание своего backup перед изменениями:**
```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110 \
  "cp /home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py \
        /home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py.bak-$(date +%Y-%m-%d-%H%M)"
```

---

## 11. Где смотреть

| Что | Где |
|---|---|
| Код | `/home/openclaw/lesnaya-skazka-bot/collector/worker_bot.py` (VPS) |
| Лог | `/home/openclaw/lesnaya-skazka-bot/logs/worker_bot.log` (VPS) |
| systemd | `/etc/systemd/system/lesnaya-worker-bot.service` (VPS) |
| journal | `journalctl -u lesnaya-worker-bot` (VPS) |
| БД | `/home/openclaw/lesnaya-skazka-bot/data/sensify.db` (VPS) |
| Service `lesnaya-api` (skazka API) | `/etc/systemd/system/lesnaya-api.service` (VPS) |

---

## 12. См. также

- [02-architecture.md](./02-architecture.md) — где бот в общей картине
- [05-restart-recovery.md](./05-restart-recovery.md) — как рестартить
- [06-backups.md](./06-backups.md) — где бэкапы кода
- [08-admin-manual.md](./08-admin-manual.md) — инструкция для админа
- [09-worker-manual.md](./09-worker-manual.md) — инструкция для горничной
