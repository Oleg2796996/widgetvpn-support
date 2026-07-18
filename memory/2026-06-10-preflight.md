# 2026-06-10: Preflight для ESP32 готов

## Найдено в системе
- WSL2 (6.6.114.1-microsoft)
- IP коллектора: 172.23.18.163 (eth0) — нужно для provision.py
- Tailscale IP: 100.92.49.28 — не подходит (для Funnel/webhook)
- USBIP модули НЕ загружены — нужны для проброса USB из Windows
- Группа dialout: есть, oleg в неё не добавлен
- esptool: v5.3.0 в venv коллектора
- sudo: требует интерактивной авторизации (NOPASSWD нет) — поэтому автоматизировать не получится

## Написано
- `~/ruview/preflight.sh` (требует sudo) — ставит usbip, модули, dialout, udev
- `~/ruview/attach_esp32.ps1` (PowerShell admin) — пробрасывает ESP32 в WSL
- `~/ruview/README.md` обновлён с инфой о preflight
- `~/ruview/flash_ruview.sh` дополнен: chmod ttyUSB auto-fix

## Что Олегу сделать ОДИН РАЗ до прихода платы
1. В WSL: `sudo bash ~/ruview/preflight.sh`
2. Перелогин (закрыть/открыть WSL-окно)
3. В PowerShell admin: `winget install --interactive --exact dorssel.usbipd-win`

## Что Олегу сделать КОГДА придёт плата
1. Воткнуть ESP32 в HP
2. PowerShell admin: `.\attach_esp32.ps1` (найдёт ESP32 автоматически)
3. WSL: `cd ~/ruview && ./flash_ruview.sh`
4. Ввести SSID/пароль, IP = 172.23.18.163
5. Через 2 мин: `tail -f /tmp/sensify.log` — увидеть пакеты
