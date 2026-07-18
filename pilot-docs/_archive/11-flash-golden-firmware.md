> # ⚠️ SUPERSEDED — НЕ ИСПОЛЬЗОВАТЬ КАК ИСТОЧНИК ПРАВДЫ ⚠️
>
> Этот файл заменён новой структурой `/pilot-docs/00-11`.
> См. **[`_archive/README.md`](./README.md)** для маппинга legacy → новые доки.
>
> Возможно, тут есть **ошибки и устаревшая информация**. Всегда проверяй в актуальных доках.
>
> ---

# 11 — Прошивка золотой прошивки (golden firmware)

**Дата:** 2026-07-15 22:18 MSK
**Автор:** Matilda (по горячим следам успешной прошивки Домик 2)
**Статус:** ✅ PROVEN — работает end-to-end (Captive → STA → /ingest → Sensify Glass live)

---

## TL;DR

**ВСЕГДА использовать `firmware.factory.bin` из `~/.pio/build/esp32-s3/`, заливать ОДНОЙ командой `write_flash 0x0 firmware.factory.bin`.**

**НИКОГА не собирать адреса вручную** (0x1000/0x8000/0x9000/...). Partition table в `firmware.factory.bin` уже встроен и согласован с прошивкой.

---

## Почему это важно

История одной ошибки (14.07–15.07.2026):

1. **Попытка 1** (14.07 вечер): залила вручную 5 партиций по адресам из чужого скрипта (0x1000/0x8000/0x9000/0xf000/0x20000) — **boot loop**. `invalid header 0xffffffff`.
2. **Попытка 2** (15.07 ~22:05): залила 6 партиций с добавленным `phy_init` (0x11000) — **всё равно boot loop**. Причина нашлась позже.
3. **Попытка 3** (15.07 22:16): залила `firmware.factory.bin` ОДНОЙ командой на `0x0` — **сразу заработало, Captive Portal поднялся через 30 сек**.

**Корень проблемы попыток 1 и 2:** partition table в `~/.pio/build/esp32-s3/` (свежий build) **НЕ СОВПАДАЕТ** с partition table из старого скрипта прошивки (`/tmp/partition_table/partition-table.bin`). В новой схеме:
- `app0` партиция по адресу `0x10000` (НЕ `0x20000`!)
- `phy_init` партиции **НЕТ** вообще
- spiffs = `0x31000`

Если заливать firmware по старому адресу `0x20000` — он попадает в пустое место → ROM bootloader не находит валидный app header → reset loop.

**`firmware.factory.bin` решает обе проблемы:**
- Partition table встроена в начало файла и заливается ОДНОВРЕМЕННО с firmware
- Невозможно ошибиться с адресами — esptool сам разбирает образ

---

## Пошаговая инструкция (PROVEN)

### Предусловия
- Плата подключена по USB к Windows
- WSL Ubuntu 22.04+ с установленным esptool
- usbipd на Windows, Persisted GUID для ESP32-S3 уже зарегистрирован (одноразово)

### Шаг 1: На Windows (powershell)
```powershell
# Найти плату
usbipd list
# Привязать к WSL (если не привязана)
usbipd bind --busid <BUSID>
# Прокинуть в WSL
usbipd attach --wsl --busid <BUSID>
```

**BUSID может меняться** между plug/unplug платы — не паникуем, делаем `usbipd list` ещё раз.

### Шаг 2: В WSL — проверить что плата видна
```bash
ls -la /dev/ttyACM*
# должно быть /dev/ttyACM0

esptool.py --chip esp32s3 --port /dev/ttyACM0 chip-id
# ожидаем: Chip type: ESP32-S3 ... MAC: 44:1b:f6:8d:b2:ac (или другой)
```

### Шаг 3: В WSL — ERASE + WRITE
```bash
# Полный сброс
esptool.py --chip esp32s3 --port /dev/ttyACM0 erase_flash

# Ждём 3 сек
sleep 3

# Проверяем что плата снова видна
ls -la /dev/ttyACM*

# ПРОШИВКА ОДНОЙ КОМАНДОЙ (займёт ~8 сек)
esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x0 /home/oleg/projects/ld2410-lesnaya/.pio/build/esp32-s3/firmware.factory.bin
```

**Ожидаемый вывод:**
```
Writing at 0x00001000... (1 %)
...
Wrote 1232896 bytes at 0x00000000 in 8.0 seconds (1232.3 kbit/s)
Verifying written data... Hash of data verified.
Hard resetting via RTS pin...
```

### Шаг 4: Power cycle (НЕ обязателен, но рекомендую)
```bash
sleep 8
# Если плата не загрузилась — soft reset
python3 -c "
import serial, time
s = serial.Serial('/dev/ttyACM0', 1200, timeout=1)
s.dtr = False
s.rts = True
time.sleep(0.1)
s.rts = False
time.sleep(0.1)
s.close()
"
```

### Шаг 5: С телефона — Captive Portal
1. Через 30–60 сек после прошивки ищём WiFi сеть **`SensWifiSetup`** (открытая, без пароля).
2. Подключаемся. iOS/Android покажут popup "Войти в сеть SensWifiSetup" или откроют браузер.
3. В форме вводим:
   - **SSID:** название твоей WiFi сети (например `dom2-wifi`)
   - **Password:** пароль от неё
   - **House name:** "Домик 2" (или другое — это просто метка для админки)
4. Нажимаем "Сохранить". Плата:
   - сохранит creds в NVS
   - перезагрузится
   - подключится к домашнему WiFi
   - начнёт POSTить `/ingest` на бэкенд

### Шаг 6: Проверка — данные идут
- В Sensify Glass (админка): http://localhost:8000 (или через туннель) → "Домик 2" должен появиться в списке
- В логах бэкенда: POST /ingest с MAC новой платы
- В БД: `SELECT * FROM devices WHERE mac = '<mac>';`

---

## Где лежат артефакты

| Файл | Где | SHA256 (на 15.07.2026) | Размер |
|---|---|---|---|
| `firmware.factory.bin` (актуальный) | `/home/oleg/projects/ld2410-lesnaya/.pio/build/esp32-s3/firmware.factory.bin` | `b9334450ef716374f75ad0e59a1db3c1669bbd31308833146f0d9c64a9bb0365` | 1 183 280 B |
| `firmware.bin` | `/home/oleg/projects/ld2410-lesnaya/.pio/build/esp32-s3/firmware.bin` | `f529f7e4...` | 1 117 744 B |
| `firmware.bin` (backup) | `/home/oleg/.openclaw/workspace/firmware-backups/firmware-v6.3.2-efuse-mac-le.bin` | `f529f7e4...` | 1 117 744 B |
| `bootloader.bin` (актуальный) | `/home/oleg/projects/ld2410-lesnaya/.pio/build/esp32-s3/bootloader.bin` | `3a06e81d...` | 19 984 B |
| `partitions.bin` (актуальный) | `/home/oleg/projects/ld2410-lesnaya/.pio/build/esp32-s3/partitions.bin` | `aaae2888...` | 3 072 B |
| `bootloader.bin` (СТАРЫЙ, **НЕ ИСПОЛЬЗОВАТЬ**) | `/tmp/bootloader/bootloader.bin` | `3c24157c...` | 18 880 B |
| `partition-table.bin` (СТАРЫЙ, **НЕ ИСПОЛЬЗОВАТЬ**) | `/tmp/partition_table/partition-table.bin` | `67222c25...` | 3 072 B |

**КРИТИЧНО:** SHA старого bootloader/partition-table в `/tmp/` отличается от актуальных в `.pio/build/`. **Не использовать `/tmp/bootloader/` и `/tmp/partition_table/`** — они от устаревшей прошивки v6.3.0.

---

## Когда НЕЛЬЗЯ использовать `firmware.factory.bin`

`firmware.factory.bin` — это **полный образ**, включающий всё: bootloader + partition table + firmware + spiffs. Он подходит для:

- ✅ Первая прошивка новой платы
- ✅ Восстановление убитой платы (boot loop, мусор в NVS)
- ✅ Upgrade/downgrade между версиями с разными partition tables

Он **не подходит** для OTA-обновления (там нужен только `firmware.bin` по адресу `0x10000`).

---

## Recovery из boot loop

Если плата в boot loop (`TG0WDT_SYS_RST` или `invalid header` спам в serial):

```bash
# 1. Жёсткий сброс (вытащить-воткнуть USB кабель)
# 2. В WSL:
esptool.py --chip esp32s3 --port /dev/ttyACM0 erase_flash
# 3. Залить factory bin
esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write_flash 0x0 /home/oleg/projects/ld2410-lesnaya/.pio/build/esp32-s3/firmware.factory.bin
# 4. Power cycle
```

`firmware.factory.bin` всегда поднимает плату с нуля, даже если partition table битая.

---

## Уроки (для будущих агентов)

1. **`firmware.factory.bin` — единая точка правды.** Никогда не собирать адреса вручную.
2. **Partition table в `.pio/build/` обновляется при КАЖДОМ build проекта.** Если прошивка долго не пересобиралась — её partition table может отстать от актуальной.
3. **После КАЖДОЙ правки в `platformio.ini` (board, flash size, partition scheme)** — пересобрать прошивку и обновить `firmware.factory.bin` в firmware-backups.
4. **Если boot loop — НЕ паниковать.** 95% случаев лечится `firmware.factory.bin` через `0x0`.
5. **Serial монитор — лучший индикатор boot loop.** Если спам `invalid header 0xffffffff` — точно проблема с partition table / адресом firmware. Если спам `TG0WDT_SYS_RST` — точно watchdog (часто питание или неинициализированный WiFi).

---

## History

- **15.07.2026 22:18** — Первая успешная прошивка этим методом (Домик 2, MAC `44:1b:f6:8d:b2:ac`). Captive Portal поднялся, /ingest пошёл сразу.
- **15.07.2026 ~22:00** — Два предыдущих захода с ручной сборкой адресов — boot loop, разобрана причина (mismatch partition table).
- **14.07.2026 ~22:00** — Первая попытка прошивки Домик 2 (тогда плата была в boot loop, лечилась ручной заливкой v6.3.2 — но это было неправильное лечение).
