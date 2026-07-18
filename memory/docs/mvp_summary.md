# MVP — Сводный план первого релиза (v2.0)

> **Проект:** Senswifi / Sensify — модуль контроля активности
> **Версия:** 2.0 (2026-07-02 11:52 MSK)
> **Согласовано:** Олег 2026-07-02 11:34 MSK (вариант 4) + 11:52 MSK (роль «работник» + 4 события)
> **VPS для бота:** 159.255.37.40 (Frankfurt, DE) — пароль в `secrets/vps-bot-eu.env`
> **Детальная документация:**
> - `activity_algorithm.md` — алгоритм верификации активности
> - `architecture.md` — архитектура + SensorVerifier + сеть
> - `bot_design.md` — Telegram-бот (роль «работник»)
> - `2026-07-02-igor-call.md` — исходный разговор с Игорем
> - `2026-07-02-activity-tracking.md` — текущий статус спринта

---

## 🎯 Что делаем в MVP

**End-to-end сценарий Иванова (4 верифицируемых события):**

> **16:00 пт** Работник встречает гостей → бот: «Домик 1 заселён» → датчик в течение 5 мин подтверждает появление людей → ✅ заселение верифицировано
>
> **11:00 сб** Работник принимает домик при выселении → бот: «Домик 1 выселен» → датчик в течение 5 мин подтверждает отсутствие движения → ✅ выселение верифицировано → **бот рассылает ВСЕМ работникам задачу на уборку**
>
> **11:08 сб** Иванова жмёт /clean, выбирает домик 1 → бот: «Уборка начата» → датчик в течение 3 мин подтверждает движение → ✅ начало уборки верифицировано
>
> **11:53 сб** Иванова жмёт /done → ActivityEngine считает verified-минуты → Иванова видит: «Заявлено 28, верифицировано 22 (79%), к оплате 220₽»
>
> **Каждый шаг** → событие в БД → видно в дашборде Игоря (timeline по домику + KPI)

**Включено в MVP:**
- ✅ Модели данных (Worker, House, GuestStay, CleaningSession, EventVerification)
- ✅ Алгоритм верификации активности (continuous-with-tolerance)
- ✅ **SensorVerifier — верификация 4 событий (check-in, check-out, start, done)**
- ✅ Telegram-бот для работников (одна роль = check-in + уборка)
- ✅ Рассылка задачи на уборку ВСЕМ работникам после check-out
- ✅ Дашборд Игоря: timeline событий + KPI + аномалии
- ✅ Расчёт оплаты по verified минутам
- ✅ Deploy бота на VPS в Frankfurt

**НЕ в MVP (Phase 2+):**
- ❌ Push-уведомления о новых задачах в реальном времени (в MVP — polling или webhook)
- ❌ Mini-app в Telegram
- ❌ Round-robin назначение работников (MVP: кто первая нажала)
- ❌ Бонусы/штрафы за интенсивность
- ❌ Экспорт в 1С / бухгалтерию
- ❌ Носимый датчик, контроль стройки, контроль физ. активности рабочих
- ❌ Патент
- ❌ Multi-tenant (несколько владельцев)
- ❌ White-label

---

## 📋 Чеклист реализации (задачи по порядку)

### Блок 1: Данные + SensorVerifier (3-4 часа)

| # | Задача | Файл | Статус |
|---|--------|------|--------|
| 1 | Создать `cleaning_models.py` (5 SQLAlchemy-таблиц, **с полями верификации**) | `collector/cleaning_models.py` | ⏳ |
| 2 | Worker (одна роль — заменяет admin+cleaner) | `collector/cleaning_models.py` | ⏳ |
| 3 | House (с `owner_id` для будущего multi-tenant) | `collector/cleaning_models.py` | ⏳ |
| 4 | GuestStay (поля `check_in_verified`, `check_out_verified`, `confidence`, `evidence_json`) | `collector/cleaning_models.py` | ⏳ |
| 5 | CleaningSession (поля `start_verified`, `start_confidence`) | `collector/cleaning_models.py` | ⏳ |
| 6 | EventVerification (отдельный audit trail) | `collector/cleaning_models.py` | ⏳ |
| 7 | Подключить модели в `database.py` (auto-create tables) | `collector/database.py` | ⏳ |
| 8 | Seed-скрипт: домики room1/room2, Олег = owner, один тестовый worker | `scripts/seed_cleaning.py` | ⏳ |
| 9 | Реализовать `SensorVerifier` (verify_check_in, verify_check_out, verify_cleaning_started) | `collector/sensor_verifier.py` | ⏳ |
| 10 | Unit-тесты SensorVerifier (минимум 6 кейсов) | `tests/test_sensor_verifier.py` | ⏳ |

### Блок 2: ActivityEngine (1 час)

| # | Задача | Файл | Статус |
|---|--------|------|--------|
| 11 | Реализовать `ActivityEngine` (resample, calc, intensity, anomaly) | `collector/activity_engine.py` | ⏳ |
| 12 | Unit-тесты (9 кейсов из `activity_algorithm.md`) | `tests/test_activity_engine.py` | ⏳ |

### Блок 3: CleaningService — бизнес-логика (2 часа)

| # | Задача | Файл | Статус |
|---|--------|------|--------|
| 13 | `check_in(house_id, worker_id, guest_count, notes)` — создать GuestStay, поставить в очередь на верификацию | `collector/cleaning_service.py` | ⏳ |
| 14 | `check_out(stay_id, worker_id)` — закрыть GuestStay, поставить в очередь на верификацию, **триггерить рассылку задачи** | `collector/cleaning_service.py` | ⏳ |
| 15 | `start_cleaning(house_id, worker_id)` — создать CleaningSession, поставить в очередь на верификацию старта | `collector/cleaning_service.py` | ⏳ |
| 16 | `finish_cleaning(session_id, worker_id)` — закрыть сессию, вызвать ActivityEngine, рассчитать выплату | `collector/cleaning_service.py` | ⏳ |
| 17 | **Async worker** для верификации (sleep 5 мин, проверить данные датчика, записать EventVerification) | `collector/cleaning_service.py` | ⏳ |
| 18 | **Notifier** — после верификации check-out рассылает задачу всем работникам (через webhook на бот) | `collector/cleaning_service.py` | ⏳ |
| 19 | Подключить в `main.py` (FastAPI startup — запустить async workers) | `collector/main.py` | ⏳ |

### Блок 4: Telegram-бот (3-4 часа) — deploy на 159.255.37.40

| # | Задача | Файл | Статус |
|---|--------|------|--------|
| 20 | Подключиться к VPS 159.255.37.40 по SSH (использовать пароль из secrets) | manual | ⏳ |
| 21 | Поднять Python venv, установить aiogram 3.x | `/opt/senswifi-bot/venv/` | ⏳ |
| 22 | Создать структуру `cleaner_bot.py` | `/opt/senswifi-bot/cleaner_bot.py` | ⏳ |
| 23 | FSM регистрации работника (`/start` → имя → готово) | `cleaner_bot.py` | ⏳ |
| 24 | FSM `/checkin` (домик → гости → заметки) | `cleaner_bot.py` | ⏳ |
| 25 | FSM `/checkout` (домик → готово) | `cleaner_bot.py` | ⏳ |
| 26 | FSM `/clean` (домик → готово) | `cleaner_bot.py` | ⏳ |
| 27 | FSM `/done` (домик → готово) | `cleaner_bot.py` | ⏳ |
| 28 | Обработка webhook от коллектора (рассылка задачи всем работникам) | `cleaner_bot.py` | ⏳ |
| 29 | Inline-кнопки (выбор домика, подтверждения) | `cleaner_bot.py` | ⏳ |
| 30 | Логирование в `/var/log/senswifi-bot/bot.log` + rotation | `cleaner_bot.py` | ⏳ |
| 31 | systemd-юнит `cleaner-bot.service` (auto-restart, on-boot) | `/etc/systemd/system/cleaner-bot.service` | ⏳ |
| 32 | Настроить firewall (открыть порт для webhook, если нужно) | `ufw` | ⏳ |

### Блок 5: API endpoints (1-1.5 часа)

| # | Задача | Файл | Статус |
|---|--------|------|--------|
| 33 | `GET /api/cleanings/sessions?house_id=&from=&to=` (список) | `collector/dashboard_api.py` | ⏳ |
| 34 | `GET /api/cleanings/sessions/{id}` (детали + график) | `collector/dashboard_api.py` | ⏳ |
| 35 | `GET /api/cleanings/stays?house_id=&from=&to=` | `collector/dashboard_api.py` | ⏳ |
| 36 | `GET /api/cleanings/stays/{id}` | `collector/dashboard_api.py` | ⏳ |
| 37 | `GET /api/cleanings/timeline/house/{id}` (полный timeline) | `collector/dashboard_api.py` | ⏳ |
| 38 | `GET /api/cleanings/stats/summary?from=&to=` (KPI) | `collector/dashboard_api.py` | ⏳ |
| 39 | `GET /api/cleanings/workers` + `POST` (регистрация) | `collector/dashboard_api.py` | ⏳ |
| 40 | `GET /api/cleanings/houses` + `POST` (добавление) | `collector/dashboard_api.py` | ⏳ |
| 41 | `POST /api/cleanings/bot/start-cleaning` (вызов из бота) | `collector/dashboard_api.py` | ⏳ |
| 42 | `POST /api/cleanings/bot/finish-cleaning` (вызов из бота) | `collector/dashboard_api.py` | ⏳ |
| 43 | `POST /api/cleanings/bot/check-in` (вызов из бота) | `collector/dashboard_api.py` | ⏳ |
| 44 | `POST /api/cleanings/bot/check-out` (вызов из бота) | `collector/dashboard_api.py` | ⏳ |
| 45 | `POST /api/cleanings/notify-cleaning-task` (webhook endpoint для бота → рассылка) | `collector/dashboard_api.py` | ⏳ |
| 46 | `POST /api/cleanings/sessions/{id}/override` (ручная корректировка Олегом) | `collector/dashboard_api.py` | ⏳ |

### Блок 6: UI дашборда (3-4 часа)

| # | Задача | Файл | Статус |
|---|--------|------|--------|
| 47 | Новая страница `cleanings.html` (или раздел в `index.html`) | `dashboard/` | ⏳ |
| 48 | **Timeline событий** по домику (check-in → check-out → cleaning start → done) | `dashboard/` | ⏳ |
| 49 | Список уборок (таблица с фильтрами по дате/домику/работнику) | `dashboard/` | ⏳ |
| 50 | Drill-down сессии (детали + график активности + флаги) | `dashboard/` | ⏳ |
| 51 | KPI карточки (4 шт: уборок, верификация %, к выплате, аномалии) | `dashboard/` | ⏳ |
| 52 | Журнал аномалий (unverified события) | `dashboard/` | ⏳ |
| 53 | Стили в Glass UI v2 (без ломания существующего дизайна) | `dashboard/` | ⏳ |

### Блок 7: Тестирование E2E (1.5 часа)

| # | Задача | Файл | Статус |
|---|--------|------|--------|
| 54 | Seed: зарегистрировать работника Иванову в боте | manual | ⏳ |
| 55 | Seed: создать guest_stay (Check-in пт 16:00, Check-out сб 11:00) | manual | ⏳ |
| 56 | Сымитировать уборку через бота: clean → done | manual | ⏳ |
| 57 | Проверить расчёт верификации (должно быть 22 мин, 220₽) | manual | ⏳ |
| 58 | Проверить верификацию 4 событий в дашборде | manual | ⏳ |
| 59 | Открыть дашборд, увидеть timeline по домику 1 | manual | ⏳ |

### Блок 8: Deploy + Auto-recovery (1 час)

| # | Задача | Файл | Статус |
|---|--------|------|--------|
| 60 | Добавить `cleaner-bot.service` в `auto-recovery.sh` (на HP) | `~/auto-recovery.sh` | ⏳ |
| 61 | Проверить, что бот стартует после reboot VPS | manual | ⏳ |
| 62 | Настроить сбор логов с VPS на HP (опционально) | manual | ⏳ |
| 63 | Обновить `MEMORY.md` с новой архитектурой (VPS в Frankfurt, роль «работник») | `MEMORY.md` | ⏳ |
| 64 | Зафиксировать в git + push | `git commit + push` | ⏳ |

**Итого:** ~13-16 часов работы, 2-3 дня при плотной работе.

---

## 🚦 Готовность к запуску

**Что уже решено:**
- ✅ Вариант 4 (check-in/check-out через бота) — выбран
- ✅ Алгоритм continuous-with-tolerance — выбран
- ✅ Триггер = бот + интенсивность датчика — выбран
- ✅ Роль «работник» (одна роль) — выбрана
- ✅ VPS 159.255.37.40 (Frankfurt) — закреплён
- ✅ 4 события верифицируются датчиком (check-in, check-out, start clean, done)
- ✅ Рассылка задачи ВСЕМ работникам

**Что НЕ блокирует разработку:**
- Ответ Игоря на вариант 4 (мы уже идём по нему, при несогласии — обсудим)
- Подтверждение VPS (он у нас, можем подключаться)

**Можем начать Block 1-3 прямо сейчас** — они не зависят ни от чего. Блок 4 (бот) требует SSH на VPS.

---

## 🎯 Моя рекомендация

**Начать прямо сейчас** с блоков 1-3 (модели + SensorVerifier + ActivityEngine + CleaningService). Это **6-7 часов** и не зависит от VPS. Параллельно:
- Блок 4 (бот) — начнём после блоков 1-3, понадобится SSH на 159.255.37.40
- Блок 5 (API) — после блоков 1-3
- Блок 6 (UI) — после API
- Блок 7 (E2E) — финал
- Блок 8 (Deploy) — после всех тестов

**Скажи «стартуй» — и я начинаю блок 1.**

---

## 📂 Где что лежит

```
memory/
├── 2026-07-02.md                          # Главный лог дня
├── 2026-07-02-igor-call.md                # Полный транскрипт разговора с Игорем
├── 2026-07-02-activity-tracking.md        # Цели спринта + решения
├── sensify_product_roadmap.md             # Долгосрочный roadmap (senswifi.ru)
└── docs/
    ├── activity_algorithm.md              # Алгоритм верификации (v2.0)
    ├── architecture.md                    # Архитектура + SensorVerifier + VPS (v2.0)
    ├── bot_design.md                      # Бот с ролью «работник» (v2.0)
    └── mvp_summary.md                     # ЭТОТ ФАЙЛ — сводный план (v2.0)
```

```
secrets/                                    # chmod 600, НЕ в git
├── vps-bot-eu.env                          # VPS Frankfurt (159.255.37.40)
├── vps-secrets.env                         # VPS-1 (5.129.193.54) + API ключи
├── vps-access.env                          # Доступы (TOTP, токены)
├── wifi-34-8.env                           # WiFi для ESP32 (sensify)
└── restic-password.txt                     # Бэкап-репо
```
