# RuView Clean Flashing (официальный workflow)

## Что внутри
- `bootloader.bin` (18880 B, SHA256 b973d7eda...)
- `partition-table.bin` (3072 B, SHA256 67222c257c...)
- `ota_data_initial.bin` (8192 B, SHA256 7d2c7ac488...) — ОБЯЗАТЕЛЬНО!
- `esp32-csi-node.bin` (1120384 B, SHA256 e21ef94aba...) — ОРИГИНАЛ из GitHub

## Шаги

### 1. Закрой miniterm если открыт

### 2. Полная очистка + прошивка (одна команда)
```bash
cd ~/Downloads/ruview-clean
python3 -m esptool --chip esp32s3 -p /dev/cu.usbmodem101 erase_flash && \
python3 -m esptool --chip esp32s3 -p /dev/cu.usbmodem101 -b 460800 \
  --before default_reset --after hard_reset write_flash \
  --flash_mode dio --flash_size 8MB --flash_freq 80m \
  0x0     bootloader.bin \
  0x8000  partition-table.bin \
  0xf000  ota_data_initial.bin \
  0x20000 esp32-csi-node.bin
```

### 3. NVS provisioning
```bash
cd ~/RuView/firmware/esp32-csi-node
python3 provision.py --port /dev/cu.usbmodem101 --chip esp32s3 \
  --ssid "34.8" --password "***" --target-ip 192.168.1.80 --target-port 5005
```

### 4. Serial monitor
```bash
python3 -m serial.tools.miniterm /dev/cu.usbmodem101 115200
# Нажми RESET, скопируй 30-40 строк
```

## Важно
- НЕ патчим бинарник — прошивка читает SSID/пароль из NVS
- Если NVS не применится — добавь `--reset` в provision.py
- Если Band Steering мешает — используй `--ssid "Guest 34.8"` (без --password)
