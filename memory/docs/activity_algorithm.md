# Activity Algorithm — расчёт верифицированной активности

> **Версия:** 2.0 (2026-07-02 11:52 MSK)
> **Автор:** Matilda (OpenClaw)
> **Применение:** Sensify / Senswifi — модуль контроля работы работников
> **Согласовано:** Олег, 2026-07-02 11:34 MSK (continuous-with-tolerance), 11:52 MSK (верификация 4 событий)
> **Терминология:** «уборщица» и «админ» объединены в роль **работник** (worker)

---

## 🎯 Цель алгоритма

По сырым данным с LD2410C-датчика (motion/no-motion, motion_energy, distance) за интервал **от «Начала уборки» до «Закончила уборку»** определить:

1. **verified_minutes** — сколько минут реально было движение (с допуском на короткие паузы)
2. **activity_intensity** — насколько интенсивно двигались (для бонусов/штрафов)
3. **anomaly_flags** — список подозрительных событий (вторжение, простой, нет данных)

---

## 📥 Входные данные

### Сырые события от LD2410C (то, что уже пишется в `Event`)

| Поле | Тип | Описание |
|------|-----|----------|
| `ts` | datetime | Время события |
| `motion_energy` | 0–100 | Энергия движения |
| `static_energy` | 0–100 | Энергия статического присутствия |
| `distance_m` | float | Дистанция до объекта |
| `presence_score` | 0–100 | Уверенность в присутствии |
| `motion` | bool | Двигался ли объект (из фильтра) |
| `presence` | bool | Присутствует ли кто-то |

**Частота:** 1 событие / ~1 сек (LD2410C шлёт по UART в ESP32, ESP32 → UDP ~1 Гц).

### Параметры сессии

| Поле | Описание |
|------|----------|
| `session_id` | UUID уборки |
| `start_ts` | Время «Начала уборку» (из бота) |
| `end_ts` | Время «Закончила уборку» (из бота) |
| `house_id` | Какой домик |

### Настройки (из `sensors_config.json` → `nodes[house_id].activity`)

| Параметр | Default | Описание |
|----------|---------|----------|
| `motion_threshold` | 5 | Минимальный `motion_energy` для засчитывания движения |
| `pause_tolerance_sec` | 120 | Допустимая пауза без разрыва непрерывности (2 мин) |
| `min_continuous_run_min` | 3 | Минимальная длина непрерывного куска для засчитывания (отсекаем микропаузы) |
| `anomaly_gap_min` | 30 | Пауза длиннее этого = "вероятно ушла" (аномалия) |
| `sensor_offline_grace_sec` | 60 | Если датчик молчит ≤60 сек — не считаем как разрыв |

---

## 📤 Выходные данные

```python
@dataclass
class ActivityReport:
    session_id: str
    start_ts: datetime
    end_ts: datetime
    claimed_minutes: int              # Заявленное время (end_ts - start_ts)
    verified_minutes: int             # Подтверждённое время по датчику
    verification_ratio: float         # verified / claimed (0.0 - 1.0)
    activity_intensity: float         # 0.0 - 1.0 (средний motion_energy / max)
    longest_continuous_run_min: int   # Самый длинный непрерывный кусок
    total_motion_seconds: int         # Сырое время движения (без tolerance)
    anomaly_flags: list[str]          # ["intrusion_detected", "low_activity", ...]
    payout_rub: float                 # Итог к оплате
```

---

## 🧮 Алгоритм пошагово

### Шаг 1: Resample events → 1-минутные корзины

LD2410C шлёт ~1 событие/сек. За час уборки — 3600 событий. Чтобы считать дальше, агрегируем до **1-минутных корзин**.

```python
def resample_to_minutes(events: list[Event], threshold: int = 5) -> dict[int, bool]:
    """
    Возвращает {minute_offset: motion_detected}
    - minute_offset: целое число минут от session.start_ts
    - motion_detected: True, если в этой минуте был хоть один event с motion_energy >= threshold
    """
    buckets = {}
    for e in events:
        if e.ts < session_start or e.ts > session_end:
            continue
        minute_offset = int((e.ts - session_start).total_seconds() // 60)
        if e.motion_energy >= threshold:
            buckets[minute_offset] = True
        # else: None → не засчитано как движение
    return buckets
```

### Шаг 2: Continuous-with-tolerance

```python
def calculate_verified_minutes(
    buckets: dict[int, bool],
    pause_tolerance_min: int = 2,
    min_continuous_run_min: int = 3,
) -> int:
    """
    Continuous-with-tolerance:
    1. Идём по минутам от 0 до N.
    2. Если минута с движением:
       - Если нет активного run → начинаем run
       - Если есть активный run и пауза <= tolerance → продолжаем run
       - Если пауза > tolerance → закрываем run, начинаем новый
    3. Отбрасываем runs короче min_continuous_run_min (микропаузы)
    4. Суммируем длины оставшихся runs
    """
    if not buckets:
        return 0
    
    max_minute = max(buckets.keys())
    runs = []
    current_run_start = None
    current_run_last_motion = None
    
    for minute in range(max_minute + 1):
        had_motion = buckets.get(minute, False)
        
        if had_motion:
            if current_run_start is None:
                current_run_start = minute
            elif (minute - current_run_last_motion) > pause_tolerance_min + 1:
                # Gap too long → close current run
                runs.append((current_run_start, current_run_last_motion))
                current_run_start = minute
            current_run_last_motion = minute
    
    # Close last run
    if current_run_start is not None:
        runs.append((current_run_start, current_run_last_motion))
    
    # Filter short runs and sum
    verified_min = 0
    for start, end in runs:
        run_length = end - start + 1
        if run_length >= min_continuous_run_min:
            verified_min += run_length
    
    return verified_min
```

### Шаг 3: Longest continuous run (для бонусов и UI)

```python
def longest_continuous_run(buckets, pause_tolerance_min=2) -> int:
    """Самый длинный непрерывный кусок движения (с tolerance)."""
    # То же что в calculate_verified_minutes, но возвращаем max
    ...
```

### Шаг 4: Activity intensity

```python
def activity_intensity(events: list[Event], threshold: int = 5) -> float:
    """
    Средняя интенсивность движения = средний motion_energy по "движущимся" событиям / 100.
    0.0 = еле шевелилась, 1.0 = носилась как угорелая.
    
    Используется для:
    - Бонус за интенсивность (Phase 2)
    - Объяснения "почему verified < claimed" (может, она убирала медленно но качественно)
    """
    motion_events = [e for e in events if e.motion_energy >= threshold]
    if not motion_events:
        return 0.0
    avg = sum(e.motion_energy for e in motion_events) / len(motion_events)
    return min(1.0, avg / 100.0)
```

### Шаг 5: Anomaly detection

```python
def detect_anomalies(buckets, threshold_min=30) -> list[str]:
    """
    Возвращает список флагов:
    - 'low_activity': verified < 50% claimed
    - 'excessive_gap': пауза > anomaly_gap_min (вероятно, ушла)
    - 'intrusion_detected': ??? (см. ниже, не в MVP)
    - 'sensor_offline': датчик молчал >sensor_offline_grace_sec
    """
    flags = []
    claimed_min = max(buckets.keys()) + 1 if buckets else 0
    verified_min = calculate_verified_minutes(buckets)
    
    if claimed_min > 0 and verified_min / claimed_min < 0.5:
        flags.append('low_activity')
    
    # Long gaps
    for minute in range(claimed_min):
        if not buckets.get(minute, False):
            # Check if there's a gap of >threshold_min consecutive non-motion minutes
            gap = 0
            while minute + gap < claimed_min and not buckets.get(minute + gap, False):
                gap += 1
            if gap > threshold_min:
                flags.append('excessive_gap')
                break  # только один флаг достаточно
    
    return flags
```

**`intrusion_detected` для MVP:** пропускаем (нужна вторая сессия поверх первой). В UI Игорь увидит только "⚠ низкая активность" и "⚠ длинная пауза".

### Шаг 6: Расчёт оплаты

```python
def calculate_payout(
    claimed_min: int,
    verified_min: int,
    rate_per_min: float = 10.0,
    min_payout_min: int = 5,
) -> float:
    """
    Простая формула для MVP:
    payout = verified_min * rate_per_min
    Минимальная выплата: min_payout_min (защита от "1 мин = 10₽")
    """
    payout = max(verified_min, min_payout_min) * rate_per_min
    return round(payout, 2)
```

**Phase 2 (бонусы/штрафы):**

| Условие | Эффект |
|---------|--------|
| `verification_ratio >= 0.9` AND `claimed_min >= 30` | +10% к payout |
| `verification_ratio < 0.5` | payout = `claimed_min * 0.5 * rate` (штраф за обман) |
| `intensity >= 0.7` AND `verified_min >= 30` | +5% (бонус за усердие) |

---

## 📊 Пример Иванова

| Время | Событие | minute_offset | motion_energy |
|-------|---------|---------------|---------------|
| 11:25:00 | «Начала уборку» | session_start | — |
| 11:26 | Датчик: motion | 1 | 18 |
| 11:27 | Датчик: motion | 2 | 22 |
| ... | ... | ... | ... |
| 11:30 | Датчик: motion | 5 | 15 |
| 11:31-11:33 | Пауза (3 мин) | 6-8 | 0 |
| 11:34 | Датчик: motion | 9 | 25 |
| ... | ... | ... | ... |
| 11:50 | Датчик: motion | 25 | 12 |
| 11:51-11:52 | Пауза (2 мин) | 26-27 | 0 |
| 11:53 | «Закончила уборку» | session_end | — |

**Buckets (1 = motion, 0 = no motion):**

```
[1, 1, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, ?]
```

**Расчёт:**
- `claimed_min = 28` (с 11:25 до 11:53)
- Run 1: минуты 0-4 (5 мин движения), пауза до минуты 8 (4 мин) → **разрыв** (>2 мин tolerance)
- Run 2: минуты 8-24 (17 мин движения), пауза до минуты 27 (3 мин) → **разрыв** (>2 мин tolerance)
- Run 3: минута 27 (последняя, нет движения)
- `verified_min = 5 + 17 = 22` мин
- `verification_ratio = 22 / 28 = 0.786`
- `longest_run = 17` мин
- `payout = 22 × 10₽ = 220₽`

**В дашборде Игоря:**
> "Иванова, домик 1, 11:25-11:53. Заявлено 28 мин, верифицировано 22 мин (79%). К оплате: **220₽**. ⚠ 1 длинная пауза (4 мин)."

---

## 🔧 Настройки по умолчанию (для конфига)

```json
{
  "nodes": {
    "room1": {
      "filter": { ... existing ... },
      "activity": {
        "motion_threshold": 5,
        "pause_tolerance_sec": 120,
        "min_continuous_run_min": 3,
        "anomaly_gap_min": 30,
        "sensor_offline_grace_sec": 60
      }
    }
  },
  "rates": {
    "default_rate_per_min": 10.0,
    "min_payout_min": 5
  }
}
```

---

## 🧪 Юнит-тесты (что проверять)

| # | Кейс | Ожидание |
|---|------|----------|
| 1 | Пустая уборка (claimed=0, нет событий) | verified=0, payout=0, флаг `no_data` |
| 2 | Уборщица двигалась всю сессию без пауз | verified = claimed |
| 3 | Уборщица отдыхала на диване 30 мин | verified = claimed - 30, флаг `excessive_gap` |
| 4 | 3 короткие паузы по 1 мин между движением | verified = claimed (всё в одном run) |
| 5 | Уборщица ушла на 5 мин, вернулась | verified = (claimed - 5), разрыв засчитан |
| 6 | Датчик молчал 10 мин в середине | verified = claimed - 10, флаг `sensor_offline` (но НЕ разрыв если <grace) |
| 7 | Датчик молчал 2 часа из 3 | verified = 60, флаг `sensor_offline` |
| 8 | Микропаузы по 30 сек | не учитываются как разрывы |
| 9 | Уборка в 2 мин (фейковая) | verified = 0, payout = 50₽ (min_payout_min) |

---

## 📌 Open questions (для обсуждения с Игорем)

| # | Вопрос | Моя гипотеза |
|---|--------|--------------|
| 1 | Какой `rate_per_min` для MVP? | 10₽/мин (по умолчанию), настраивается |
| 2 | Что делать, если verified сильно меньше claimed (например 30%)? | Платить по verified, пометить "⚠ низкая активность" |
| 3 | Должна ли уборщица видеть свой verified или только claimed? | Видеть всё (прозрачность = доверие) |
| 4 | Что если уборщица уверяет, что датчик врёт? | Ручная отметка Игоря "verified=true override" в дашборде |
| 5 | Учитывать ли `intensity` в MVP? | Только в отчёте, в payout — Phase 2 |

---

*Документ будет обновляться по мере прояснения деталей с Игорем.*