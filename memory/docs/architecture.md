# Architecture — Activity Tracking модуль

> **Версия:** 2.0 (2026-07-02 11:52 MSK)
> **Согласовано:** Олег, 2026-07-02 11:34 MSK (вариант 4) + 11:52 MSK (роль «работник» + 4 события)
> **Применение:** Sensify / Senswifi — расширение коллектора модулем контроля работы работников
> **VPS для бота:** 159.255.37.40 (Frankfurt, DE, firstbyte.club) — пароль в `secrets/vps-bot-eu.env`

---

## 🌐 Сетевая архитектура

```
┌────────────────────────────────────────────────────────────────┐
│ 🇷🇺 Сервер Sensify (HP, сейчас → VPS-1 потом)                  │
│ • FastAPI коллектор (port 8000)                                │
│ • PostgreSQL/SQLite с данными                                  │
│ • ActivityEngine + SensorVerifier                              │
│ • Dashboard (HTML/JS)                                          │
│ • Приём UDP от датчиков (LD2410C)                              │
└────────────────────────────────────────────────────────────────┘
         ↑ HTTPS REST API
         │
┌────────┴─────────────────────────────────────────────────────────┐
│ 🇩🇪 VPS для Telegram-бота (159.255.37.40, Frankfurt)            │
│ • aiogram 3.x (polling в MVP, webhook в prod)                  │
│ • FSM-состояния в памяти процесса (MVP) или Redis (prod)        │
│ • systemd-сервис cleaner-bot.service                           │
│ • 768 MB RAM, 1 CPU, 5 GB disk                                │
└────────────────────────────────────────────────────────────────┘
         ↑ HTTPS (api.telegram.org)
         │
    ┌────┴────────────────────────────┐
    │ Telegram API (Амстердам, ~5ms) │
    └────────────────────────────────┘
         ↑ HTTPS long-polling / webhook
         │
    ┌────┴────────────┐
    │ Работники в     │
    │ Telegram (бот)  │
    └─────────────────┘
```

---

## 🎯 Цель документа

Описать, как модуль контроля активности ложится на существующий стек Sensify (`room-monitor/`) **без переписывания** того, что уже работает.

---

## 📦 Существующий стек (что есть и работает)

| Компонент | Технология | Где | Заметки |
|-----------|------------|-----|---------|
| **Коллектор** | FastAPI + uvicorn | `room-monitor/collector/` | systemd-сервис, порт 8000 |
| **БД** | SQLite | `~/room-monitor/sensify.db` | Таблица `events` уже есть |
| **UDP-листенеры** | asyncio | `ld2410c_listener.py`, `ruview_listener.py` | Порт 5007 (LD2410C), 5005 (RuView) |
| **Парсер LD2410C** | pure Python | `ld2410c_parser.py` | Извлекает motion/static energy, distance |
| **Фильтр присутствия** | pure Python | `presence_filter.py` | `sensors_config.json` → hysteresis |
| **Дашборд** | HTML + JS | `dashboard/index.html` | Glass UI v2, единый API |
| **API** | FastAPI | `dashboard_api.py` | `/api/dashboard/*`, `/api/events`, `/api/filter/*` |
| **Авто-восстановление** | bash + cron | `~/auto-recovery.sh` | Поднимает всё после перезагрузки |

---

## 🧩 Что добавляем (новые компоненты)

### 1. Модели данных (SQLAlchemy)

Новая таблица `events` уже содержит сырые события датчика. **Добавляем 4 новые таблицы:**

```python
# collector/cleaning_models.py

class Worker(Base):
    """Уборщица / дворник / электрик."""
    __tablename__ = "workers"
    id: int (PK)
    telegram_id: int (unique)        # Telegram user ID
    name: str                         # "Иванова Мария"
    phone: str | None
    role: str                         # "cleaner" | "admin" | "technician"
    rate_per_min: float               # 10.0 по умолчанию
    active: bool                      # False = уволена
    created_at: datetime
    stats: relationship "CleaningSession"


class House(Base):
    """Домик (помещение с датчиком)."""
    __tablename__ = "houses"
    id: int (PK)
    name: str                         # "Домик 1", "Домик с камином"
    node_id: int (FK на sensors config)  # = room_id в нашей системе
    address: str | None
    notes: str | None
    created_at: datetime


class GuestStay(Base):
    """Заселение/выселение гостей. Триггер для создания уборки."""
    __tablename__ = "guest_stays"
    id: int (PK)
    house_id: int (FK → houses)
    check_in_ts: datetime
    check_out_ts: datetime | None     # NULL = ещё живут
    guest_count: int                  # сколько человек (опционально)
    notes: str | None                 # "Пётр и Мария"
    recorded_by_worker_id: int (FK → workers)  # кто внёс в бот


class CleaningSession(Base):
    """Уборка: от «Начала» до «Закончила»."""
    __tablename__ = "cleaning_sessions"
    id: int (PK)
    house_id: int (FK → houses)
    worker_id: int (FK → workers)
    triggered_by_stay_id: int | None (FK → guest_stays)  # если создана из check-out
    
    # Время
    start_ts: datetime                # Когда написала "Начала"
    end_ts: datetime | None           # Когда написала "Закончила"
    
    # Результаты ActivityEngine (заполняются при close)
    claimed_min: int | None
    verified_min: int | None
    verification_ratio: float | None
    longest_run_min: int | None
    activity_intensity: float | None
    anomaly_flags: list[str]          # JSON: ["low_activity", "excessive_gap"]
    
    # Финансы
    payout_rub: float | None
    rate_per_min: float                # копия на момент сессии
    
    # Статус
    status: str                       # "active" | "closed" | "verified" | "disputed"
    
    # Audit
    created_via: str                   # "telegram" | "dashboard" | "auto"
    notes: str | None                  # комментарий Игоря если disputed


class HouseWorker(Base):
    """Какие уборщицы закреплены за каким домиком (для round-robin)."""
    __tablename__ = "house_workers"
    house_id: int (FK)
    worker_id: int (FK)
    priority: int                      # меньше =优先
```

### 2. ActivityEngine (pure Python, без зависимостей)

```python
# collector/activity_engine.py

class ActivityEngine:
    """
    Принимает list[Event] (из БД) + session boundaries + config.
    Возвращает ActivityReport.
    """
    def __init__(self, config: dict):
        self.motion_threshold = config.get("motion_threshold", 5)
        self.pause_tolerance_sec = config.get("pause_tolerance_sec", 120)
        self.min_continuous_run_min = config.get("min_continuous_run_min", 3)
        self.anomaly_gap_min = config.get("anomaly_gap_min", 30)
    
    def calculate(
        self,
        events: list[Event],
        session_start: datetime,
        session_end: datetime,
    ) -> ActivityReport:
        buckets = self._resample_to_minutes(events, session_start, session_end)
        verified_min = self._calculate_verified_minutes(buckets)
        longest_run = self._longest_continuous_run(buckets)
        intensity = self._activity_intensity(events)
        flags = self._detect_anomalies(buckets, verified_min)
        claimed_min = int((session_end - session_start).total_seconds() / 60)
        return ActivityReport(...)
```

### 3. CleaningService (бизнес-логика)

```python
# collector/cleaning_service.py

class CleaningService:
    """
    Координатор: бот ↔ БД ↔ ActivityEngine ↔ API.
    Не знает про FastAPI или aiogram — только бизнес-логика.
    """
    def __init__(self, db: Session, engine: ActivityEngine):
        self.db = db
        self.engine = engine
    
    # === Worker management ===
    def register_worker(self, telegram_id: int, name: str, role: str = "cleaner") -> Worker: ...
    def get_worker_by_telegram_id(self, telegram_id: int) -> Worker | None: ...
    
    # === Houses ===
    def create_house(self, name: str, node_id: int) -> House: ...
    def list_houses(self) -> list[House]: ...
    
    # === Guest stays (Check-in / Check-out) ===
    def check_in(self, house_id: int, recorded_by: Worker, guest_count: int = 1, notes: str = "") -> GuestStay: ...
    def check_out(self, house_id: int, recorded_by: Worker) -> GuestStay: ...  # auto-creates CleaningTask
    
    # === Cleaning sessions ===
    def start_cleaning(self, house_id: int, worker: Worker, triggered_by_stay_id: int | None = None) -> CleaningSession: ...
    def finish_cleaning(self, session_id: int) -> CleaningSession: ...
        # 1. Pull events from DB за период
        # 2. ActivityEngine.calculate()
        # 3. Save to CleaningSession
        # 4. Return for display in bot/dashboard
    
    # === Reports ===
    def get_session_report(self, session_id: int) -> ActivityReport: ...
    def list_sessions(self, house_id: int | None = None, worker_id: int | None = None, 
                      date_from: date | None = None, date_to: date | None = None,
                      limit: int = 100) -> list[CleaningSession]: ...
    def worker_stats(self, worker_id: int, period_days: int = 30) -> dict: ...
```

### 4. Telegram-бот (aiogram v3)

```python
# bots/cleaner_bot.py

from aiogram import Bot, Dispatcher, Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

class CleanerFSM(StatesGroup):
    waiting_house = State()              # "Какой домик?"
    waiting_check_in_guests = State()    # "Сколько гостей?"
    confirm_check_in = State()
    confirm_check_out = State()
    waiting_start_clean = State()
    waiting_end_clean = State()
    in_cleaning = State()

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message, worker: Worker):
    """Регистрация или приветствие."""
    if worker is None:
        await message.answer("Привет! Как тебя зовут?")
        await state.set_state(CleanerFSM.waiting_name)
    else:
        await message.answer(
            f"Привет, {worker.name}!\n\n"
            "Команды:\n"
            "🏠 /checkin — Гости заехали\n"
            "🚪 /checkout — Гости уехали\n"
            "🧹 /clean — Начать уборку\n"
            "✅ /done — Закончить уборку\n"
            "📊 /stats — Моя статистика за неделю"
        )

@router.message(Command("clean"))
async def cmd_clean(message: Message, state: FSMContext, worker: Worker):
    """Начать уборку."""
    houses = cleaning_service.list_houses()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=h.name, callback_data=f"clean_start:{h.id}")]
        for h in houses
    ])
    await message.answer("Выбери домик для уборки:", reply_markup=kb)
    await state.set_state(CleanerFSM.waiting_start_clean)

@router.callback_query(F.data.startswith("clean_start:"))
async def on_clean_start(callback: CallbackQuery, state: FSMContext, worker: Worker):
    house_id = int(callback.data.split(":")[1])
    session = cleaning_service.start_cleaning(house_id, worker)
    await callback.message.edit_text(
        f"🧹 Уборка начата!\n\n"
        f"Домик: {session.house.name}\n"
        f"Время: {session.start_ts.strftime('%H:%M')}\n\n"
        f"Когда закончишь — напиши /done"
    )
    await state.clear()
```

### 5. API endpoints (FastAPI)

```python
# collector/dashboard_api.py — добавить:

@router.get("/cleanings/sessions")
async def list_cleaning_sessions(
    house_id: int | None = None,
    worker_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict: ...

@router.get("/cleanings/sessions/{session_id}")
async def get_cleaning_session(session_id: int) -> dict: ...

@router.get("/cleanings/stats/summary")
async def cleaning_stats_summary(
    date_from: date | None = None,
    date_to: date | None = None,
) -> dict:
    """Сводка для главной страницы дашборда."""
    # {total_sessions, total_claimed_min, total_verified_min, 
    #  total_payout_rub, avg_verification_ratio, by_worker: [...]}

@router.get("/cleanings/workers")
async def list_workers() -> list[dict]: ...

@router.post("/cleanings/workers")
async def create_worker(payload: WorkerCreate) -> dict: ...

@router.get("/cleanings/houses")
async def list_houses() -> list[dict]: ...

@router.post("/cleanings/houses")
async def create_house(payload: HouseCreate) -> dict: ...

@router.post("/cleanings/sessions/{session_id}/override")
async def override_verification(session_id: int, payload: OverridePayload) -> dict:
    """Игорь вручную помечает сессию как verified=true (если датчик не работал)."""
    # Записывает audit trail
```

### 6. UI в дашборде

**Новая вкладка/раздел в `dashboard/index.html`:**

| Страница | Что показывает |
|----------|----------------|
| **/cleanings** | Список уборок: уборщица, домик, время, заявлено/верифицировано, к выплате, статус |
| **/cleanings/stats** | Графики: сколько часов убрано за неделю, по уборщицам, по домикам |
| **/cleanings/workers** | Список уборщиц: имя, телеграм, ставка, статистика |
| **/cleanings/houses** | Список домиков с привязкой к node_id |

**Фильтры:** дата, уборщица, домик, статус (active/verified/disputed)

---

## 🔄 End-to-end flow (sequence diagram)

```
Уборщица         Telegram Bot       CleaningService       ActivityEngine       DB
   │                  │                    │                     │              │
   │  /clean          │                    │                     │              │
   ├─────────────────►│                    │                     │              │
   │                  │  start_cleaning()  │                     │              │
   │                  ├───────────────────►│                     │              │
   │                  │                    │ INSERT CleaningSession(           │
   │                  │                    │   status='active',   │            │
   │                  │                    │   start_ts=now)      │            │
   │                  │                    ├────────────────────────────────────►│
   │                  │                    │                     │              │
   │  "Уборка начата" │                    │                     │              │
   │◄─────────────────┤                    │                     │              │
   │                  │                    │                     │              │
   │ [убирается 28 мин, датчик пишет события в events]            │              │
   │                  │                    │                     │              │
   │  /done           │                    │                     │              │
   ├─────────────────►│                    │                     │              │
   │                  │  finish_cleaning() │                     │              │
   │                  ├───────────────────►│                     │              │
   │                  │                    │ SELECT events       │              │
   │                  │                    │   WHERE ts BETWEEN  │              │
   │                  │                    ├─────────────────────┼─────────────►│
   │                  │                    │◄────────────────────┼──────────────┤
   │                  │                    │                     │              │
   │                  │                    │  calculate()        │              │
   │                  │                    ├───────────────────►│              │
   │                  │                    │◄───────────────────┤              │
   │                  │                    │  ActivityReport     │              │
   │                  │                    │                     │              │
   │                  │                    │  UPDATE CleaningSession            │
   │                  │                    │   SET end_ts, claimed, verified... │
   │                  │                    ├────────────────────────────────────►│
   │                  │                    │                     │              │
   │  "Готово!        │                    │                     │              │
   │   Заявлено 28    │                    │                     │              │
   │   Верифицировано │                    │                     │              │
   │   22 мин         │                    │                     │              │
   │   К оплате 220₽" │                    │                     │              │
   │◄─────────────────┤                    │                     │              │
```

---

## 📁 Итоговая структура файлов

```
room-monitor/
├── collector/
│   ├── activity_engine.py        # NEW (pure Python, ~200 LOC)
│   ├── cleaning_models.py        # NEW (SQLAlchemy, ~150 LOC)
│   ├── cleaning_service.py       # NEW (бизнес-логика, ~300 LOC)
│   ├── database.py               # + импорт cleaning_models (auto-create tables)
│   ├── dashboard_api.py          # + 8 новых endpoints
│   ├── sensors_config.json       # + секция "activity" в каждом node
│   └── (existing files без изменений)
│
├── dashboard/
│   ├── index.html                # + вкладка "Уборки" (отдельная страница)
│   └── cleanings.html            # NEW (опционально, можно inline)
│
└── bots/
    └── cleaner_bot.py            # NEW (отдельный процесс, ~400 LOC)

memory/docs/
├── activity_algorithm.md         # DONE — детальный алгоритм
├── architecture.md               # ЭТОТ ДОКУМЕНТ
├── bot_design.md                 # NEXT
└── ui_wireframes.md              # NEXT
```

---

## 🔗 Что НЕ меняем (изоляция)

| Компонент | Почему не трогаем |
|-----------|-------------------|
| `ld2410c_listener.py` | Он уже пишет в `events` — мы **читаем** эти данные из БД, не трогая listener |
| `presence_filter.py` | Фильтр occupancy работает отдельно. Мы добавляем свой фильтр, не ломая старый |
| `dashboard/index.html` | Glass UI v2 работает. Добавляем новую страницу/раздел, не ломая старое |
| `auto-recovery.sh` | Допишем запуск бота, не трогая существующую логику восстановления |

---

## 🧠 Новый модуль: SensorVerifier

Верифицирует **факт события** (а не длительность) в окне N мин после сообщения работника.

```python
# collector/sensor_verifier.py

class SensorVerifier:
    """
    Подтверждает, что событие (check-in / check-out / start_cleaning) 
    реально произошло, по данным датчика в заданном окне.
    """
    
    def __init__(self, config: dict):
        self.motion_threshold = config.get("motion_threshold", 5)
        self.presence_threshold = config.get("presence_threshold", 30)
        self.max_distance_m = config.get("max_distance_m", 6.0)
    
    def verify_check_in(
        self,
        events: list[Event],
        window_sec: int = 300,
        min_motion_events: int = 3,
    ) -> VerificationResult:
        """
        После check-in в течение 5 мин должны появиться люди.
        Критерий verified: 
          • presence_score > presence_threshold И
          • motion_energy > motion_threshold (≥3 события) И
          • distance_m < max_distance_m
        """
        window_events = [e for e in events 
                        if e.ts >= check_in_ts 
                        and e.ts <= check_in_ts + timedelta(seconds=window_sec)]
        
        motion_count = sum(1 for e in window_events if e.motion_energy >= self.motion_threshold)
        has_presence = any(e.presence_score >= self.presence_threshold for e in window_events)
        in_range = any(e.distance_m <= self.max_distance_m for e in window_events if e.distance_m)
        
        verified = motion_count >= min_motion_events and has_presence and in_range
        confidence = min(1.0, motion_count / (min_motion_events * 2))
        
        return VerificationResult(
            verified=verified,
            confidence=confidence,
            evidence={
                "window_events_count": len(window_events),
                "motion_count": motion_count,
                "avg_motion_energy": avg_motion_energy(window_events),
                "max_motion_energy": max_motion_energy(window_events),
                "has_presence": has_presence,
                "in_range": in_range,
            },
            status="verified" if verified else "failed",
        )
    
    def verify_check_out(
        self,
        events: list[Event],
        window_sec: int = 300,
        max_motion_events: int = 1,
    ) -> VerificationResult:
        """
        После check-out в течение 5 мин в домике должно быть тихо.
        Критерий verified:
          • motion_energy < motion_threshold (допускаем ≤1 событие) И
          • presence_score < presence_threshold
        """
        # Зеркально verify_check_in, но с инвертированными условиями
        ...
    
    def verify_cleaning_started(
        self,
        events: list[Event],
        window_sec: int = 180,
    ) -> VerificationResult:
        """
        После 'Начала уборку' в течение 3 мин должно быть движение.
        """
        # То же что verify_check_in, но короче окно и слабее критерий
        ...
```

### Новая модель: EventVerification (audit trail)

```python
class EventVerification(Base):
    """
    Audit trail для каждого шага сценария.
    Нужна Игорю для прозрачности ('почему дашборд показал то-то').
    """
    __tablename__ = "event_verifications"
    id: int (PK)
    related_type: str                # "guest_stay" | "cleaning_session"
    related_id: int                  # FK
    
    check_type: str                  # "check_in" | "check_out" | "cleaning_started"
    window_sec: int
    
    # Результат
    verified: bool
    confidence: float                # 0.0 - 1.0
    evidence_json: str               # JSON с детальными метриками
    
    # Тайминги
    trigger_ts: datetime             # когда работник написал в бота
    completed_at: datetime | None    # когда получили результат
    status: str                      # "pending" | "verified" | "failed" | "timeout"
    error_message: str | None        # если датчик молчал
```

---

## 📊 Расширения моделей

### GuestStay — добавляем поля верификации

```python
class GuestStay(Base):
    __tablename__ = "guest_stays"
    id: int (PK)
    house_id: int (FK)
    check_in_ts: datetime
    check_out_ts: datetime | None
    guest_count: int
    notes: str | None
    recorded_by_worker_id: int (FK)
    
    # НОВОЕ: верификация датчиком
    check_in_verified: bool | None          # True/False/None (ещё не проверяли)
    check_in_verified_at: datetime | None
    check_in_confidence: float | None
    check_in_evidence_json: str | None
    
    check_out_verified: bool | None
    check_out_verified_at: datetime | None
    check_out_confidence: float | None
    check_out_evidence_json: str | None
```

### CleaningSession — добавляем верификацию старта

```python
class CleaningSession(Base):
    __tablename__ = "cleaning_sessions"
    id: int (PK)
    house_id: int (FK)
    worker_id: int (FK)
    triggered_by_stay_id: int | None (FK)
    
    start_ts: datetime
    end_ts: datetime | None
    
    # Результаты ActivityEngine (при close)
    claimed_min: int | None
    verified_min: int | None
    verification_ratio: float | None
    longest_run_min: int | None
    activity_intensity: float | None
    anomaly_flags_json: str | None
    
    # НОВОЕ: верификация старта
    start_verified: bool | None           # датчик подтвердил, что работник в домике
    start_verified_at: datetime | None
    start_confidence: float | None
    start_evidence_json: str | None
    
    # Финансы
    payout_rub: float | None
    rate_per_min: float
    
    status: str                           # "active" | "closed" | "verified" | "disputed"
    created_via: str
    notes: str | None
```

---

## 📡 Как бот взаимодействует с коллектором

**Бот не имеет прямого доступа к БД.** Он ходит в коллектор по HTTPS REST API.

### Бот → Коллектор (исходящие)

| Endpoint | Что делает |
|----------|------------|
| `POST /api/cleanings/workers` | Регистрация работника |
| `GET /api/cleanings/workers` | Список работников (для рассылки) |
| `GET /api/cleanings/houses` | Список домиков (для inline-кнопок) |
| `POST /api/cleanings/stays/check-in` | Зафиксировать заселение |
| `POST /api/cleanings/stays/check-out` | Зафиксировать выселение → триггерит рассылку задачи |
| `POST /api/cleanings/sessions/start` | Начать уборку |
| `POST /api/cleanings/sessions/{id}/finish` | Закончить уборку → ActivityEngine |
| `POST /api/cleanings/notify-cleaning-task` | Рассылка задачи (бот вызывает сам себя) |

### Коллектор → Бот (webhook)

Когда `check-out` подтверждён датчиком, коллектор вызывает webhook бота:
```
POST https://159.255.37.40/bot/notify
{
  "type": "cleaning_task_available",
  "house_id": 1,
  "house_name": "Домик 1",
  "triggered_by_stay_id": 1245,
  "check_out_verified": true
}
```

Бот получит webhook → разошлёт всем работникам.

**Для MVP:** webhook можно заменить на polling (бот сам периодически спрашивает коллектор "есть новые задачи?"). Проще в настройке.

---

## 📁 Итоговая структура файлов (обновлённая)

```
room-monitor/
├── collector/
│   ├── activity_engine.py        # NEW (pure Python, ~200 LOC)
│   ├── sensor_verifier.py        # NEW (pure Python, ~150 LOC)
│   ├── cleaning_models.py        # NEW (SQLAlchemy, ~200 LOC) — с полями верификации
│   ├── cleaning_service.py       # NEW (бизнес-логика, ~400 LOC)
│   ├── database.py               # + импорт cleaning_models (auto-create tables)
│   ├── dashboard_api.py          # + 12 новых endpoints
│   ├── sensors_config.json       # + секция "activity" в каждом node
│   └── (existing files без изменений)
│
├── dashboard/
│   ├── index.html                # + вкладка "Уборки" (отдельная страница)
│   └── cleanings.html            # NEW (или inline)
│
└── bots/
    └── cleaner_bot.py            # NEW (отдельный процесс, ~500 LOC)

deployed на VPS 159.255.37.40 (Frankfurt):
└── /opt/senswifi-bot/
    ├── cleaner_bot.py            # скопирован из репо
    ├── .env                      # TELEGRAM_BOT_TOKEN, COLLECTOR_URL
    └── venv/                     # Python venv
```

---

## 🔐 Безопасность

| Угроза | Защита |
|--------|--------|
| Бот шлёт спам в коллектор | API key в заголовке `X-Bot-Token` (env `COLLECTOR_BOT_TOKEN`) |
| Бот видит данные чужих работодателей | В API всегда фильтр по `owner_id` (Phase 2) |
| Telegram ID спуфнут | Проверка через Telegram webhook signature (встроено в aiogram) |
| Пароль VPS утечёт | Хранится в `~/.openclaw/workspace/secrets/vps-bot-eu.env` (chmod 600), не в git |