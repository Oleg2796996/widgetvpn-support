# Sensify mmWave Transition Plan

**Goal:** Replace unstable Wi-Fi sensing (RuView) with mmWave radar (LD2410C) for reliable presence, distance, and breathing detection.

## Phase 1: Preparation & Diagnostics (June 21 - June 26)
- [x] **GPIO Mapping:** Defined TX=18, RX=17 for ESP32-S3.
- [x] **Initial Test:** Attempted simple UART bridge (Result: Static data, suspected baud rate mismatch).
- [x] **Research:** Identified `MyLD2410` library and 256,000 baud default rate.
- [x] **Diagnostic Firmware:** Developed and flashed `v0.8-diag` (UART 256k -> Serial 115k). Probe failed at all 9 baud rates. **EXCLUDED software problem.**
- [x] **CortexMesh Query:** Published request for verified S3+LD2410 stacks (post #e778da5b-b724-456b-a2bc-ca57b8014206).
- [x] **Bridge:** usbipd tunnel from WSL to ESP32-S3 (BUSID 3-4, COM6) — works.

## Phase 2: Hardware Validation (USER ACTION REQUIRED, June 26 evening)
- [ ] **Power Check:** Is the LD2410C LED on? VCC-GND = 5V with multimeter?
- [ ] **Wiring Check:** Try flipping TX/RX wires (ESP RX<-LD2410 TX may be inverted).
- [ ] **Direct Test:** Connect LD2410C directly to USB-UART adapter (CH340/CP2102) at 256000 baud and observe raw output.
- [ ] **Once sensor responds:** Re-flash diagnostic firmware `ld2410c_diagnostic.ino.bak` (the one with full LD2410 protocol) and run probe again.

## Phase 3: Integration & Tuning (June 27+)
- [ ] **Data Pipeline:** Radar $\to$ ESP32 $\to$ Sensify Backend $\to$ Dashboard.
- [ ] **Calibration:** Tune presence/breathing thresholds for the specific room.
- [ ] **UI Update:** Replace RuView vitals with mmWave radar metrics on the dashboard.

**Current Status (handoff 2026-06-26 08:55):**
- Firmware `ld2410c_baud_sweep.cpp` currently flashed on ESP32-S3.
- Project dir: `/home/oleg/.openclaw/workspace-senior-developer/ld2410c_diagnostic/`
- Original diagnostic source backed up as `ld2410c_diagnostic.ino.bak`.
- PlatformIO config: `platformio.ini` filter = `-<*> +<ld2410c_baud_sweep.cpp>` (need to change back to `ld2410c_diagnostic` for Phase 3).
- Full flash layout: bootloader @ 0x0000, partitions @ 0x8000, firmware @ 0x10000.
- Baud sweep result: **0 bytes from sensor on all 9 baud rates** → hardware problem.
- Next debug session: user will be physically near the board to check wiring/power.

---

---

## ✅ 2026-07-15 11:09 — Домик 1 (офис): УСПЕШНО ПРОТЕСТИРОВАНО ОЛЕГОМ В ОФИСЕ

**Контекст:** Олег взял прошитую плату v6.3.2 в офис, проверил полный end-to-end сценарий.

**Результат (по словам Олега, 11:09 MSK):**

1. ✅ **Captive Portal `SensWifiSetup` поднялся** сразу при включении.
2. ✅ **Олег подключился с телефона**, ввёл SSID/пароль офисной сети + название домика.
3. ✅ **Плата вышла в STA**, успешно подключилась к роутеру, пошла серия `/ingest` на бэкенд.
4. ✅ **Sensify Glass показывает корректно** — датчик, дистанция, уверенность, статус присутствия.
5. ⏳ **Вечером:** прошить **вторую** плату (MAC `44:1b:f6:8d:b2:ac`, та что была в boot loop) и протестировать бота.
6. ⏳ **После:** готовы к реальному пилоту с гостем.

**Корневая причина вчерашнего boot loop — УТОЧНЁНА (15.07.2026 22:18):**

- **Домик 1 (Node 1) работает БЕЗ phy_init** — он залит factory bin'ом, где phy_init партиции НЕТ в новой partition table.
- **На второй плате (MAC `44:1b:f6:8d:b2:ac`) была залита прошивка по СТАРОМУ адресу `0x20000`** (OTA-схема со старым partition table от 13.06.2026).
- **Новая partition table (от 12.07.2026) переехала:** `app0` теперь по `0x10000` (не `0x20000`), phy_init партиции **НЕТ** вообще, spiffs = `0x31000`.
- ROM bootloader не находил валидный app header → `invalid header 0xffffffff` → reset loop.
- **Раньше это списали на отсутствие `phy_init`** — НЕПРАВИЛЬНАЯ ГИПОТЕЗА. Phy_init не был причиной, был совпадением.

**Правильный фикс (15.07.2026 22:18, PROVEN):**

1. **Взять `firmware.factory.bin` из `~/.pio/build/esp32-s3/`** — это полный образ (bootloader + partition table + firmware + spiffs).
2. **Залить ОДНОЙ командой:**
   ```bash
   esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
     write_flash 0x0 /home/oleg/projects/ld2410-lesnaya/.pio/build/esp32-s3/firmware.factory.bin
   ```
3. Невозможно ошибиться с адресами — partition table уже встроена в образ.

**Полная инструкция:** `pilot-docs/03-firmware.md` (канон, обновлён 2026-07-17 08:46). Legacy: `pilot-docs/_archive/11-flash-golden-firmware.md`.

**MAC vs v6.3.2 — ОБА работают:**

| Плата | MAC | Установка | Node ID | Статус |
|---|---|---|---|---|
| Домик 1 (офис) | `E0:72:A1:D6:38:B0` | Олег, 14.07 19:34 | 1 | ✅ office-tested 15.07 11:09 |
| Домик 2 (дом) | `44:1b:f6:8d:b2:ac` | 15.07.2026 22:18 | 2 (auto) | ✅ **DONE** — factory bin подход |

**Уроки (для будущего, чтобы не повторять):**

1. **❌ НЕ собирать адреса flash вручную** — это путь к boot loop. Использовать `firmware.factory.bin` ОДНОЙ командой на `0x0`.
2. **❌ НЕ заливать `firmware.bin` по `0x20000` вслепую** — адрес app партиции может меняться при обновлении `platformio.ini` (board, flash size, partition scheme). Всегда сверяться с актуальным partition table в `.pio/build/esp32-s3/partitions.bin`.
3. **❌ НЕ верить старым скриптам прошивки** — если partition table переехала, `/tmp/bootloader/` и `/tmp/partition_table/` устаревают. SHA старого partition table = `67222c25…` от 13.06.2026. SHA нового = `aaae2888…` от 12.07.2026.
4. **❌ НЕ галлюцинировать "первую плату"** — это `E0:72:A1:D6:38:B0` (по Persistent GUID в PnP), а не помнить "точно откуда-то".
5. **❌ НЕ утверждать, что `bind` сработал**, если `usbipd list` пуст. Всегда проверять `ls /dev/ttyACM*`.
6. **❌ НЕ писать "phy_init fix" без проверки** — Домик 1 работает БЕЗ phy_init, значит это была неверная гипотеза, не правило. Реальная причина boot loop — mismatch partition table.
7. **❌ НЕ шить плату в USB download mode без устойчивого USB-соединения** — если плата в boot loop, USB enumeration слетает, и `usbipd attach` отвалится.
5. ✅ **При прошивке ESP32-S3 с partition table на OTA-схеме — заливать ВСЕ партиции**, включая `phy_init` (0x11000) и при необходимости NVS (0x9000). Иначе WiFi-radio не инициализируется → watchdog.
6. ✅ **После заливки — обязательно Power Cycle** (вытащить-воткнуть USB), иначе bootloader может работать со старой копией.
7. ✅ **`auto-flash-esp32.sh` старый** — работает без админа только если `bind` уже был сделан раньше (Persisted GUID). После перезагрузки HP `bind` слетает → нужен админ.
8. ✅ **Создавать пустой `phy_init.bin` через `dd if=/dev/zero of=phy_init.bin bs=1024 count=4`** если нет готового — 4 KB нулей, адрес `0x11000`.
