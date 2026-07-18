# ESP32-S3 + PlatformIO: USB-CDC Serial через WSL — УСПЕХ

**Дата:** 2026-06-28
**Плата:** ESP32-S3 DevKitC-1 (N8R8, 8MB PSRAM)
**Окружение:** WSL2 Ubuntu 24.04, esptool v5.3.0, platformio через ~/.platformio/packages/

## Главный урок
**Arduino-ESP32 для ESP32-S3 по умолчанию пишет Serial в UART0 (GPIO1/GPIO3), а не в USB-CDC.**
На плате ESP32-S3 DevKitC-1 нет USB-UART моста, поэтому текст «уходит в пустоту»,
а PuTTY/minicom на Windows через USB-CDC читает только USB-JTAG CDC — и видит пустой экран.

## Фикс: добавить в platformio.ini
```
[env:esp32s3]
platform = espressif32
board = esp32-s3-devkitc-1
framework = arduino
build_flags = 
    -DARDUINO_USB_CDC_ON_BOOT=1
    -DARDUINO_USB_MODE=1
```
Без этих двух флагов Serial.print идёт в UART0, и USB-CDC молчит.

## Процесс прошивки через WSL + usbipd
```bash
# 1. На Windows PowerShell (админ):
usbipd unbind --busid 3-3
usbipd bind --busid 3-3
usbipd attach --wsl --busid 3-3

# 2. В WSL:
ls /dev/ttyACM0   # должен появиться

# 3. Чтение Serial (важно: открыть порт ДО reset):
python3 -c "
import serial, time
ser = serial.Serial('/dev/ttyACM0', 115200, timeout=2)
ser.dtr = False; ser.rts = True; time.sleep(0.1)
ser.rts = False; ser.dtr = False
time.sleep(8); buf = ser.read(8000)
print(buf.decode('utf-8', errors='replace'))
"

# 4. Сборка (incremental после первой):
cd <project> && pio run

# 5. Заливка (быстрее напрямую esptool):
source /home/oleg/room-monitor/.venv/bin/activate
python3 -m esptool --chip esp32s3 --port /dev/ttyACM0 --baud 921600 write-flash \
  0x0 .pio/build/<env>/bootloader.bin \
  0x8000 .pio/build/<env>/partitions.bin \
  0xe000 ~/.platformio/packages/framework-arduinoespressif32/tools/partitions/boot_app0.bin \
  0x10000 .pio/build/<env>/firmware.bin
```

## Что работает ✅
- Чип живой (chip_id ESP32-S3 rev v0.2, MAC 44:1b:f6:8d:b2:ac)
- USB-CDC Serial через WSL — виден весь вывод (boot ROM + Arduino + custom)
- Прошивка `ld2410c_baud_sweep` (свежесобранная) показывает: на 256000 baud максимум шума (240 bytes) но без валидных фреймов F4F3F2F1 или FDFCFBAF
- На alt GPIO (4/5, 6/7, 15/16) — 0 байт везде

## Что НЕ работает ❌
- LD2410C не отвечает. Подозрения:
  - Физически не подключен к GPIO17/18
  - Нет питания 5V на датчике
  - Нет общего GND
  - TX/RX swapped (но тогда должен быть хоть какой-то noise)
- GPIO17 и GPIO18 притянуты к земле (0V) даже с INPUT_PULLUP, что-то их замыкает

## Что сделано в эту сессию
1. Расшарил плату в WSL через usbipd (unbind/bind/attach)
2. Собрал и залил 3 прошивки через PIO:
   - blink_test (для верификации) — РАБОТАЕТ ✅
   - ld2410c_diagnostic — РАБОТАЕТ ✅ (видим PROBE ERROR)
   - ld2410c_baud_sweep — РАБОТАЕТ ✅ (видим все baud)
3. ADC диагностика GPIO — нашла что GPIO17/18 притянуты к земле
4. Попытка отправить config команды на 256000 baud — 0 ответов
5. **ВЫВОД: проблема в физике, не в коде.**
