# Session Seed — 2026-06-26 evening (для Олега)

## Я в WSL на HP
- Hostname: `DESKTOP-L3GKJ27`, Tailscale: `100.92.49.28`
- Local services: Sensify :8000, Chatstats :8091
- SSH self: closed (use VPS-1 `5.129.193.54` key `~/.ssh/id_ed25519_vps`)

## Sensify mmWave — главная задача на вечер
**Статус:** прошивка `ld2410c_baud_sweep` на ESP32-S3 даёт **0 байт на всех скоростях**. Software 100% OK, проблема hardware.

**Читай в первую очередь:**
1. `memory/2026-06-26-handoff.md` — 13 секций, 10.7KB — общий план
2. `memory/sensify/ld2410c_hw_checklist_2026-06-26.md` — 368 строк, 12KB — детальный чек-лист

## 4-фазный план на вечер (15-20 мин)
**Phase 1: Power (3 мин)**
- LED датчика горит? (5V нужно, НЕ 3.3V — datasheet явно)
- Мультиметр: VCC=4.8-5.2V, GND continuity <1Ω
- OUT pin: wave hand → 0V↔5V switch

**Phase 2: USB-UART direct test (7 мин) — САМЫЙ БЫСТРЫЙ ДИАГНОЗ**
- CH340/CP2102 подключить прямо к LD2410C (минуя ESP32)
- `screen /dev/ttyUSB0 256000` (или minicom)
- Должны видеть `F4 F3 F2 F1 ... F8 F7 F6 F5` каждые ~100ms
- Если тишина на 256000 → sweep 9600, 19200, 38400, 57600, 115200, 230400, 460800

**Phase 3: ESP32 integration (5 мин, если Phase 2 OK)**
- TX/RX swap на GPIO17/18
- Запустить diagnostic firmware на найденной скорости

**Phase 4: Voltage divider (если данные есть, но глючит)**
- Module TX (5V) → 10kΩ R1 → ESP RX → 20kΩ R2 → GND
- 5V × 20/30 = 3.33V (безопасно для ESP32)

## Ключевые команды
- **Factory reset:** `FD FC FB FA A2 04 03 02 01` (вернёт 256000 baud)
- **Data frame:** header `F4F3F2F1`, footer `F8F7F6F5`
- **Command frame:** header `FDFCF BFA`, footer `04030201`

## Текущее состояние
- ESP32-S3: подключен через usbipd (BUSID 3-4, COM6, /dev/ttyACM0)
- Sensify API: работает (PID 83687)
- Chatstats: работает (PID 58397)
- Tunnels к VPS: работают (PID 399052)
- Прошивка: `ld2410c_baud_sweep.cpp` (минимальная, не full diagnostic)
- **Полная диагностика:** `ld2410c_diagnostic.ino.bak` — раскомментировать src_filter, пересобрать, прошить

## Brave Search API
- Активен, ключ в `~/.openclaw/workspace/secrets/brave-search.env` (chmod 600)
- Заголовок: `X-Subscription-Token: <key>`
- URL: `https://api.search.brave.com/res/v1/web/search?q=...&count=N`
- ⚠️ Использовать `--compressed` flag для gzip

## Что НЕ делать вечером
- Не использовать cron @reboot (только Task Scheduler для recovery)
- Не пересобирать прошивку для смены WiFi (использовать `provision.py`)
- Не трогать аппаратно без Олега физически
- Не пиши Brave API ключ в логи/MEMORY/чат

## Hw-debug-expert verdict
7 ранжированных причин "0 байт на всех скоростях":
1. Wrong baud rate (~40%) — кто-то мог послать 0xA1
2. TX/RX swapped (~25%)
3. No/insufficient power (~15%) — 5V нужно
4. Missing common ground (~10%)
5. Module already changed baud rate (~5%)
6. Faulty module (~5%)
7. ESP32 UART misconfigured (~rare)

## Если датчик мёртв
- Заказать замену: HLK-LD2410C, ~$7-10, Hi-Link official store
- Пока ждём: wire up second ESP32-S3 или тестировать с другим UART sensor
