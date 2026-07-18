#!/bin/bash
# auto-flash-esp32.sh — запускается при следующей сессии
# Пробует подключить ESP32 через usbipd, прошить direct variant

set -e
echo "=== Auto-flash ESP32 script started: $(date) ==="

# 1. Проверяем есть ли уже ttyACM (если да, сразу шьём)
if [ -e /dev/ttyACM0 ]; then
    echo "✓ /dev/ttyACM0 already exists"
else
    echo "→ Trying to bind/attach ESP32..."
    /mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command "usbipd unbind --busid 3-3" 2>&1 | head -3
    sleep 2
    /mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command "usbipd bind --busid 3-3" 2>&1 | head -3
    sleep 2
    /mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command "usbipd attach --wsl --busid 3-3" 2>&1 | head -5
    sleep 5
fi

# 2. Проверяем
if [ -e /dev/ttyACM0 ]; then
    echo "🎉 /dev/ttyACM0 ready!"
    FIRMWARE="/home/oleg/.openclaw/workspace/tmp/ld2410c-direct/.pio/build/esp32s3/firmware.bin"
    if [ -f "$FIRMWARE" ]; then
        echo "→ Flashing direct variant..."
        python3 -m esptool --chip esp32s3 --port /dev/ttyACM0 write-flash 0x0 "$FIRMWARE" 2>&1 | tail -20
    fi
else
    echo "✗ No ttyACM0 — manual intervention needed"
fi
