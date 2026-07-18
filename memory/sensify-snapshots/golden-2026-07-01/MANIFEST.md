# Sensify Golden Snapshot — 2026-07-01 21:35 MSK

**Статус:** ЭТАЛОН. Использовать как точку отката если что-то сломаем.

## Файлы (sha256)

```
5d1cddb3a6f28f491dcd55585c3a035f3efd1a6404384201e8f993e67a18cbfa  index.html           (59505 B)
7f23f6050c8bca07617f3383283a601fdf9327f087c791f5e2f3ceb26ab70668  i18n.json            ( 5757 B)
448ab28b11827a2468928ad1d1fb7dfc97c3ed874a40193074f9a9bebe4926f4  dashboard_api.py     (11512 B)
```

## Что входит (Sprint 5-7.45)

### Frontend (`index.html`)
- ✅ Glass UI v2: cyan/magenta/green акценты, dark theme
- ✅ 3 KPI плитки: ◉ Присутствие, ↔ Дистанция, ⌗ Уверенность
- ✅ 3-колонная раскладка плиток (orb + dist + det)
- ✅ **График на всю ширину** (chart-card span 12)
- ✅ **Радар + События** бок о бок (span 6 + span 6)
- ✅ Супер-Радар: 9 колец (0–6м), cyan=motion, magenta=static
- ✅ NOISE_FLOOR adaptive: `presence ? 3 : 8`
- ✅ staticDominates: `static - motion >= 5 && static >= 8`
- ✅ Peak-зона ×1.6 яркость, range labels в 4 углах
- ✅ Distance: правая ось Y 0–6м (отдельная от основной)
- ✅ Smooth confidence: `100 - res_cm`
- ✅ iOS Safari: meta cache-bust + media query ≤920px
- ✅ CSS-точки в tooltip'ах (cyan/magenta/green) вместо эмодзи
- ✅ 6 tooltip'ов со структурой «заголовок + перенос + значения»
- ✅ Заголовки столбцов в events (Время/Состояние/Дист./Зона/Уверен.)
- ✅ Дистанция в events = motion_distance_m/static_distance_m (как в плитке)
- ✅ Удалена drawHeatmap_DISABLED (6.3 KB мёртвого кода)

### i18n (`i18n.json`)
- 63 ключа RU + 63 EN
- Включает: events-h-time/state/dist/zone/conf, sr-*, distance-sub-motion/static

### Backend (`dashboard_api.py`)
- /api/dashboard/{summary,timeseries,gates/latest,health} — все 200
- /api/events — возвращает motion_distance_m, static_distance_m, detection_distance_m
- /gates/latest — расширен: presence, motion_energy, static_energy
- timeseries: detection_distance_m + smooth confidence (100 - res_cm)

## Live state (на момент снапшота)

```
data_age_sec: 4.1
events_last_min: 24
n_events_total: 321246
first_event_ts: 2026-06-17 12:57:16
latest_event_ts: 2026-07-01 18:35:06
db_size: 46.9 MB
ESP32 IP: 192.168.1.146 (WLAN)
Sensify: WSL 172.23.18.163:8000 (uvicorn PID 36331+worker)
Relay: Windows 0.0.0.0:5007 (PowerShell PID 9844)
Tunnels: VPS-1 5.129.193.54 :20000/:20001 (alive)
```

## Откат (если что-то сломаем)

```bash
# Один файл:
cp memory/sensify-snapshots/golden-2026-07-01/index.html ~/room-monitor/dashboard/

# Все три сразу:
cp memory/sensify-snapshots/golden-2026-07-01/*.{html,json,py} ~/room-monitor/dashboard/
cp memory/sensify-snapshots/golden-2026-07-01/dashboard_api.py ~/room-monitor/collector/

# Рестарт:
pkill -f "uvicorn collector.dashboard_api"  # Sensify поднимется через auto-recovery
# Или вручную:
cd ~/room-monitor && /home/oleg/room-monitor/.venv/bin/python3 -m uvicorn collector.dashboard_api:app --host 0.0.0.0 --port 8000
```

## Сравнение с текущим (если подозрение на регресс)

```bash
diff memory/sensify-snapshots/golden-2026-07-01/index.html ~/room-monitor/dashboard/index.html
diff memory/sensify-snapshots/golden-2026-07-01/i18n.json ~/room-monitor/dashboard/i18n.json
diff memory/sensify-snapshots/golden-2026-07-01/dashboard_api.py ~/room-monitor/collector/dashboard_api.py
```

## Не входит в snapshot (но тоже важно)

- **PowerShell relay** (`/home/oleg/room-monitor/scripts/relay-watchdog-v2.sh`, порт 5007) — в cron `*/1 * * * *`
- **Tunnel watchdog** (`/home/oleg/room-monitor/scripts/tunnel-watchdog.sh`) — в cron `*/2 * * * *`
- **DB schema** (`/home/oleg/room-monitor/sensify.db`) — 46.9 MB
- **ESP32 прошивка** (`~/.openclaw/workspace/tmp/ld2410c-final/firmware/firmware.factory.bin`) — engineering mode

## Создано

- **2026-07-01 21:35 MSK** по запросу Олега ("сохрани в долгосрочную память")
- **Sprint-сессия:** 5 → 7.45 (всё работает, Олег доволен "идеально")
- **Live проверено:** hard reload + скрины подтвердили все 6 tooltip'ов, layout, заголовки событий, унификация дистанции
