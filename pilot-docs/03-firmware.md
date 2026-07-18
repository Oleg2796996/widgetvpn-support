# 03 — Прошивка ESP32-S3 (Sensify / Лесная сказка)

> **TL;DR:** Golden build = `firmware-v6.3.2-efuse-mac-le.factory.bin` (1,183,280 bytes). Заливать ОДНОЙ командой `esptool write_flash 0x0 firmware.factory.bin` на `0x0`. Partition table встроена в factory bin, невозможно ошибиться с адресами.

**Snapshot:** 2026-07-17 05:34 UTC
**Compiled by:** Matilda 🦞

---

## 1. Текущая версия (v6.3.2)

| Параметр | Значение |
|---|---|
| **Версия** | v6.3.2 (тег `v6.3.2-efuse-mac-le`) |
| **Git commit** | `366afcd` |
| **SHA-256** | `f529f7e46c3fde1539c4e3f8166ae27b93b1ef46fba31df942a5a917554fc121` |
| **Размер .bin** | 1,117,744 bytes (~1.07 MB) |
| **Размер .factory.bin** | 1,183,280 bytes (~1.13 MB) |
| **Зависимости** | LD2410C, ESP32-S3, WiFi STA, Captive Portal, NVS, OTA |
| **Платы в проде** | 2 (Домик 1: `E0:72:A1:D6:38:B0`, Домик 2: `44:1B:F6:8D:B2:AC`) |
| **Где исходники** | `/home/oleg/projects/ld2410-lesnaya/` |
| **Где бэкап** | `/home/oleg/.openclaw/workspace/firmware-backups/firmware-v6.3.2-efuse-mac-le.factory.bin` |

---

## 2. Файлы в `firmware-backups/`

```
firmware-v5.bin                                 # 1,066,992 — legacy
firmware-v6-captive-portal.bin                  # 1,117,344 — v6.0 с Captive
firmware-v6.1.0-302-redirect-clean.bin          # 1,181,552 — эксперимент
firmware-v6.1.0-apple-success.bin               # 1,181,456 — эксперимент
firmware-v6.1.0-cloudflare-tunnel.bin           # 1,181,680 — эксперимент
firmware-v6.1.0-empty-ssid-no-deps.bin          # 1,181,552 — эксперимент
firmware-v6.1.0-mac-register-5s.bin             # 1,181,680 — промежуточный
firmware-v6.1.0-mac-register.bin                # 1,181,680 — первый с MAC
firmware-v6.1.0-meta-refresh-fix.bin            # 1,181,632 — фикс
firmware-v6.1.0-sensitivity-high.bin            # 1,181,680 — эксперимент
firmware-v6.2-captive-html.bin                  # 1,117,552 — v6.2
firmware-v6.3-mac-auto-reg.bin                  # 1,117,712 — v6.3
firmware-v6.3.1-efuse-mac.bin                   # 1,117,744 — v6.3.1 (eFuse)
firmware-v6.3.2-efuse-mac-le.bin                # 1,117,744 — v6.3.2 (LE fix) ← рабочая
firmware-v6.3.2-efuse-mac-le.factory.bin       # 1,183,280 — FACTORY BIN ← GOLDEN
```

**GOLDEN BUILD = `firmware-v6.3.2-efuse-mac-le.factory.bin`.** Только он для прошивки.

---

## 3. Как прошивать

### 3.1 Оборудование

- **ESP32-S3 DevKitC-1** (любой вариант с USB-C)
- USB-C кабель (с data, не только питание)
- Windows: **usbipd** (WinUSB driver для платы)
- WSL: `/dev/ttyACM0` (или `ACM1` если две платы)

### 3.2 Windows-side: bind платы (ОДИН раз после перезагрузки HP)

```powershell
# PowerShell от админа:
usbipd list
# Найти ESP32-S3 (BUSID 3-4 например)
usbipd bind --busid 3-4
usbipd attach --wsl --busid 3-4
```

WSL увидит плату как `/dev/ttyACM0`.

> **⚠️ После перезагрузки HP `bind` слетает!** Нужен админ на Windows для повторного bind. У Ирины нет admin'а — поэтому Олег делает bind сам. См. [05-restart-recovery.md](./05-restart-recovery.md#usbipd).

### 3.3 WSL-side: проверить, что плата видна

```bash
ls -la /dev/ttyACM*
# Должно быть: crw-rw---- 1 root dialout 166, 0 ... /dev/ttyACM0
# Если пусто: bind не сработал, плата не прицепилась
```

### 3.4 Заливка factory bin (ОДНОЙ командой)

```bash
# Перейти в папку с .bin
cd /home/oleg/.openclaw/workspace/firmware-backups

# Залить ОДНОЙ командой на 0x0
esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x0 firmware-v6.3.2-efuse-mac-le.factory.bin
```

**Что произойдёт:**
- esptool увидит factory bin, распарсит embedded partition table.
- Зальёт bootloader, partition table, NVS, otadata, phy_init, app, spiffs.
- **Невозможно ошибиться с адресами** — все они встроены в factory bin.

**После прошивки:**
- **Power Cycle обязателен!** Вытащить-воткнуть USB, иначе bootloader может работать со старой копией.
- Плата поднимет Captive Portal `SensWifiSetup` (AP, без пароля).
- Captive Portal настраивает SSID + password + room name.

### 3.5 Альтернативный вариант: PlatformIO build + flash

```bash
cd /home/oleg/projects/ld2410-lesnaya

# Билд (без заливки)
~/.platformio/penv/bin/pio run

# Билд + заливка
~/.platformio/penv/bin/pio run --target upload

# Только factory bin
~/.platformio/penv/bin/pio run --target buildfs
ls -la .pio/build/esp32-s3/firmware.factory.bin
```

---

## 4. Partition table (актуальная)

**В новой partition table (от 12.07.2026) для v6.3.x:**

| Адрес | Размер | Имя | Описание |
|---|---|---|---|
| `0x0000` | 0x10000 | bootloader | Second-stage bootloader |
| `0x8000` | 0x1000 | partition_table | Сама таблица |
| `0x9000` | 0x6000 | nvs | NVS storage (24 KB) |
| `0xF000` | 0x2000 | otadata | OTA data (8 KB) |
| `0x11000` | 0x1000 | phy_init | PHY init data (4 KB) |
| `0x20000` | 0x200000 | ota_0 | App slot 0 (2 MB) |
| `0x220000` | 0x200000 | ota_1 | App slot 1 (2 MB) |
| `0x420000` | — | spiffs | SPIFFS partition |

**SHA новой partition table:** `aaae2888…` (от 12.07.2026)
**SHA старой partition table:** `67222c25…` (от 13.06.2026, **deprecated**)

**Изменения в новой:**
- `app0` теперь по `0x10000` (не `0x20000` как раньше)
- `phy_init` по `0x11000` (4 KB)
- spiffs по `0x420000` (был `0x310000`)

> **❌ НЕ заливать вручную `firmware.bin` по `0x20000`!** Это путь к boot loop. Использовать **factory bin** на `0x0`.

---

## 5. Footguns и уроки (по прошивке)

### 5.1 Boot loop (15.07.2026) — НЕ phy_init!

**Что произошло:**
- 14.07.2026 залили v6.3.2 на Домик 1 — работает.
- 15.07.2026 утром пытались залить v6.3.2 на Домик 2 (MAC `44:1B:F6:8D:B2:AC`) — boot loop.

**Ложная гипотеза (отвергнута):** "Без `phy_init` WiFi-radio не инициализируется → watchdog".

**Реальная причина (15.07.2026 22:18):** **mismatch partition table**. Старый скрипт заливал `firmware.bin` по `0x20000` (старая схема). Новая partition table от 12.07 переехала — `app0` теперь по `0x10000`. ROM bootloader не находил валидный app header → `invalid header 0xffffffff` → reset loop.

**Доказательство:** Домик 1 работает БЕЗ phy_init, залитый factory bin'ом. Если бы phy_init был причиной — Домик 1 бы тоже не работал.

**Правильный фикс:** factory bin на `0x0` ОДНОЙ командой. Done.

### 5.2 "Без phy_init" — не правило

> **❌ НЕ утверждать, что "phy_init обязателен".** Зависит от partition table. ESP-IDF не создаёт её автоматически, но в factory bin она встроена.

Если всё-таки нужно прошить **отдельный phy_init** (в кастомной сборке):
```bash
# Создать 4 KB нулей
dd if=/dev/zero of=/tmp/phy_init.bin bs=1024 count=4

# Залить на 0x11000
esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x11000 /tmp/phy_init.bin
```

### 5.3 `WiFi.macAddress()` — пустая строка

> **❌ НЕ использовать `WiFi.macAddress()`** в `setup()` до `WiFi.begin()` — возвращает пустую строку.

**Правильно:** `ESP.getEfuseMac()` — всегда работает.

```cpp
// В main.cpp:308-322 (v6.3.1+)
uint64_t mac = ESP.getEfuseMac();
char MAC_STR[18];
snprintf(MAC_STR, sizeof(MAC_STR), "%02X:%02X:%02X:%02X:%02X:%02X",
    (uint8_t)(mac >> 0),  (uint8_t)(mac >> 8),
    (uint8_t)(mac >> 16), (uint8_t)(mac >> 24),
    (uint8_t)(mac >> 32), (uint8_t)(mac >> 40));
```

**Важно:** little-endian! `>> 0,8,16,24,32,40` (не `>> 40,32,24,...`).

### 5.4 Bootloader живёт по `0x0` (не `0x10000`!)

> **❌ НЕ заливать `firmware.bin` по `0x0` или `0x10000`** — это затирает bootloader!

`firmware.bin` — это только app (без bootloader). Заливать по адресу `app` партиции (`0x10000` или `0x20000` в зависимости от partition table).

**Безопасный вариант:** всегда `firmware.factory.bin` по `0x0` — он содержит всё.

### 5.5 Power Cycle после прошивки

> **✅ ОБЯЗАТЕЛЬНО** вытащить-воткнуть USB после заливки. Иначе bootloader может работать со старой копией в RAM.

### 5.6 USB enumeration слетает в boot loop

> **❌ Если плата в boot loop, USB enumeration слетает, и `usbipd attach` отвалится.** Перезагрузить HP + повторить bind.

### 5.7 Несколько плат одновременно

WSL видит как `/dev/ttyACM0` (первая) и `/dev/ttyACM1` (вторая). Если обе подключены и обе в boot loop — `esptool` может зависнуть. **Сначала одну плату — прошить, проверить, потом вторую.**

---

## 6. Captive Portal (первичная настройка)

После заливки и Power Cycle:
1. ESP32 поднимет AP `SensWifiSetup` (без пароля).
2. Подключиться с телефона/ноутбука.
3. Captive Portal откроется автоматически (или `http://192.168.4.1/`).
4. Ввести:
   - **SSID** (WiFi-сеть для платы, 2.4 GHz)
   - **Password**
   - **Room name** (например, "Домик 1")
5. Submit → плата рестартится → подключается к WiFi → шлёт POST /ingest.

Подробно — [11-captive-portal.md](./11-captive-portal.md).

---

## 7. Rollback (если что-то пошло не так)

```bash
# Откатить код (v6.2, без eFuse, но с Captive)
cd /home/oleg/projects/ld2410-lesnaya
git checkout v6.2.0-captive-html
~/.platformio/penv/bin/pio run
# Или залить готовый .bin
esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x0 /home/oleg/.openclaw/workspace/firmware-backups/firmware-v6.2-captive-html.factory.bin
```

**Доступные теги:**
- `v6.3.2-efuse-mac-le` (текущая)
- `v6.3.1-efuse-mac` (eFuse, но с big-endian багом)
- `v6.3-mac-auto-reg` (авто-регистрация в БД, но через WiFi.macAddress)
- `v6.2-captive-html` (Captive, но без MAC)
- `v6.1` (Captive, без MAC, рабочая ingest)
- `v5` (legacy, без Captive)

---

## 8. Quick reference: команды

```bash
# === Билд ===
cd /home/oleg/projects/ld2410-lesnaya
~/.platformio/penv/bin/pio run                       # build
~/.platformio/penv/bin/pio run --target upload        # build + flash (по platformio.ini)
ls -la .pio/build/esp32-s3/firmware.factory.bin       # путь к factory bin

# === Прошивка ===
esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x0 /home/oleg/.openclaw/workspace/firmware-backups/firmware-v6.3.2-efuse-mac-le.factory.bin

# === Мониторинг ===
esptool.py --chip esp32s3 --port /dev/ttyACM0 chip_id          # MAC, chip id
~/.platformio/penv/bin/pio device monitor --port /dev/ttyACM0  # serial monitor (Ctrl+] для выхода)

# === Проверка после прошивки ===
ls /dev/ttyACM*                                                # плата видна?
# Power Cycle (USB)
sleep 3
# Captive Portal должен подняться через 5-10 сек
# Можно сканировать WiFi — увидеть SensWifiSetup

# === Если плата в boot loop ===
# 1. Проверить ls /dev/ttyACM* — если пусто, перезагрузить HP + повторить usbipd bind
# 2. Power Cycle платы (вытащить-воткнуть USB)
# 3. Если не помогло — заново прошить factory bin
```

---

## 9. См. также

- [05-restart-recovery.md](./05-restart-recovery.md#usbipd) — bind/attach
- [06-backups.md](./06-backups.md) — где бэкапы
- [07-footguns.md](./07-footguns.md) — все грабли
- [11-captive-portal.md](./11-captive-portal.md) — настройка WiFi
