# 11 — Captive Portal (первичная настройка Wi-Fi на плате)

> **Что:** Captive Portal — это Wi-Fi точка доступа `SensWifiSetup`, которую ESP32 поднимает при первом включении (или после сброса NVS). Через веб-форму настраивается SSID, пароль Wi-Fi сети и имя домика.

**Snapshot:** 2026-07-17 05:34 UTC
**Compiled by:** Matilda 🦞

---

## 1. Когда нужен Captive Portal

| Сценарий | Действие |
|---|---|
| **Новая плата** (только что прошита) | Captive поднимется автоматически |
| **Сменили роутер** (новый SSID/пароль) | Reset NVS → Captive поднимется снова |
| **Сменили имя домика** (было «Домик 1», стало «Домик 1А») | Можно через Captive или через `/setup` в браузере |
| **Плата потеряла Wi-Fi** (роутер перезагрузился, долго не было) | Если credentials сохранены — авто-реконнект. Если нет — Captive |

---

## 2. Как поднять Captive Portal

### 2.1 С нуля (новая плата)

1. Прошить factory bin: `esptool write_flash 0x0 firmware.factory.bin`.
2. Power Cycle (вытащить-воткнуть USB).
3. Через 5-10 сек ESP32 поднимет AP `SensWifiSetup` (без пароля).
4. Captive Portal откроется автоматически на устройстве (или `http://192.168.4.1/` в браузере).

### 2.2 Сброс NVS (для уже настроенной платы)

**Через serial monitor (pio device monitor):**
1. Подключиться к плате serial'ом.
2. Нажать кнопку **RST** на ESP32.
3. Или через NVS erase:
   ```bash
   esptool.py --chip esp32s3 --port /dev/ttyACM0 erase_flash
   # Потом заново прошить factory bin
   ```

**Через UI (если плата уже в сети):**
1. Зайти в браузер на IP платы (например `http://192.168.1.146/setup`).
2. Кнопка «Сбросить Wi-Fi настройки».
3. Плата рестартится → поднимает `SensWifiSetup`.

---

## 3. Что вводить в Captive Portal

**Форма (1 страница):**

| Поле | Что вводить | Пример |
|---|---|---|
| **Wi-Fi SSID** | Имя Wi-Fi сети (2.4 GHz!) | `WIFI_SSID_DEF` или `Domik-1` |
| **Wi-Fi Password** | Пароль Wi-Fi | `mypassword123` |
| **Room name** | Название домика (для дашборда) | `Домик 1` |

**ВАЖНО:**
- Только **2.4 GHz**! ESP32-S3 не поддерживает 5 GHz.
- SSID и пароль **чувствительны к регистру**!
- Имя домика **должно совпадать** с тем, что в БД (`houses.name`). Иначе датчик будет в `devices.house_name`, но `houses.name` — нет (Sensify Glass UI работает, но бот не найдёт).

---

## 4. Что происходит после Submit

1. Плата сохраняет SSID, password, room name в **NVS** (Non-Volatile Storage).
2. Плата **рестартится**.
3. При старте:
   - Подключается к Wi-Fi (`WiFi.begin(ssid, password)`).
   - Если успех — получает IP, шлёт POST `/ingest`.
   - Если fail (неправильный SSID/пароль) — через 30 сек поднимает `SensWifiSetup` снова.
4. POST `/ingest` отправляет MAC (eFuse), room_id, node_id, sensor data.
5. Бэкенд auto-register (см. [02-architecture.md](./02-architecture.md)):
   - SELECT по MAC — если есть, UPDATE house_name.
   - Если нет — INSERT new device, `node_id = MAX+1`.

---

## 5. Как проверить, что Captive отработал

### 5.1 На HP (Sensify Glass)

```bash
# Сразу после Submit, через 30-60 сек
curl -s -m 5 "https://desktop-l3gkj27.tail7ed80f.ts.net/api/dashboard/rooms" | python3 -m json.tool
# Должен быть новый room_id, motion/static energy > 0 (если в комнате кто-то есть)
```

### 5.2 На VPS (skazka)

```bash
ssh -i ~/.ssh/id_ed25519_vps -p 2091 openclaw@100.108.89.110
sqlite3 /home/openclaw/lesnaya-skazka-bot/data/sensify.db \
  "SELECT id, name, room_id, node_id FROM houses ORDER BY id;"
# Если есть новый домик (по имени из Captive) — значит плата сама его НЕ создала, нужно руками
# Создать:
sqlite3 /home/openclaw/lesnaya-skazka-bot/data/sensify.db <<'SQL'
INSERT INTO houses (owner_id, name, code, room_id, node_id)
VALUES (1, 'Домик 3', 'dom3', 'r003', 3);
SQL
```

> ⚠️ **VPS houses и HP devices — разные таблицы.** Sensify Glass UI читает `devices.house_name`, бот использует `houses.name`. После добавления нового домика — **вручную** создать в `houses` (VPS).

### 5.3 В serial monitor

```bash
~/.platformio/penv/bin/pio device monitor --port /dev/ttyACM0
# Должно быть:
# [WiFi] connected, IP=192.168.1.147
# [Ingest] POST /ingest, 320 bytes, HTTP 200
# [Sensor] presence=true, motion=15, static=8
```

---

## 6. Типичные проблемы

### 6.1 Captive Portal не открывается на телефоне

**Причина 1:** Телефон не подключился к AP.
- Проверить: Wi-Fi сети → должна быть `SensWifiSetup` без пароля.
- Если нет — AP не поднялся. Power Cycle платы.

**Причина 2:** Captive детект не сработал.
- Открыть `http://192.168.4.1/` вручную в браузере.
- Или `http://192.168.4.1/setup`.

**Причина 3:** Captive HTML не отдаётся (старая прошивка v6.1, без meta refresh fix).
- Прошить factory bin v6.3.2.

### 6.2 Submit не сохраняется

**Причина 1:** NVS заполнена или повреждена.
- `esptool erase_flash` → перепрошить.

**Причина 2:** SSID/пароль содержат спецсимволы (`&`, `=`, `+`, пробелы).
- NVS хранит как plain text, но в Captive HTML escape не всегда правильно.
- **Workaround:** использовать простой пароль (только ASCII), без спецсимволов.

### 6.3 После Submit плата не подключается к Wi-Fi

**Причина 1:** SSID/пароль неправильные.
- В serial monitor: `[WiFi] status=WL_CONNECT_FAILED`.
- Решение: Captive Portal заново.

**Причина 2:** 5 GHz вместо 2.4 GHz.
- ESP32-S3 не поддерживает 5 GHz! Использовать 2.4 GHz.

**Причина 3:** Роутер далеко / сигнал слабый.
- Проверить: телефон видит эту сеть? Сколько «палочек»?

**Причина 4:** Captive Portal, и DHCP роутера не выдаёт IP.
- В serial monitor: `[WiFi] connected, IP=0.0.0.0`.
- Проверить DHCP на роутере.

### 6.4 Плата подключается, но не шлёт данные

**Причина 1:** Funnel/Tailscale не работает.
- `curl https://desktop-l3gkj27.tail7ed80f.ts.net/` — должен быть 200.
- Если 502 — см. [05-restart-recovery.md](./05-restart-recovery.md).

**Причина 2:** DNS не резолвит Tailscale Funnel URL.
- В serial monitor: `[Ingest] DNS failed`.
- Решение: в прошивке захардкожен URL, должен работать. Если нет — проверить `WiFi.hostname`.

---

## 7. Captive Portal HTML (что внутри)

Captive Portal — это **одна HTML страница** на `192.168.4.1/`:

```html
<!DOCTYPE html>
<html>
<head>
  <title>SensWifiSetup</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
</head>
<body>
  <h1>🌲 Sensify Captive Portal</h1>
  <form action="/save" method="POST">
    <label>Wi-Fi SSID: <input name="ssid" required></label><br>
    <label>Wi-Fi Password: <input name="password" type="password"></label><br>
    <label>Room name: <input name="room" required></label><br>
    <button type="submit">Сохранить</button>
  </form>
</body>
</html>
```

**Endpoint `/save` (POST):**
- Принимает `ssid`, `password`, `room`.
- Сохраняет в NVS.
- Отвечает «OK, рестартимся».
- Плата делает `ESP.restart()`.

**Где в коде:** `/home/oleg/projects/ld2410-lesnaya/src/captive.cpp` + `captive.h`.

---

## 8. Multi-Wi-Fi (если нужно несколько сетей)

**Сейчас:** одна сеть (один SSID + password в NVS).

**Если нужно несколько** (например, основной + гостевой):
- В `src/captive.cpp` можно расширить до массива.
- Сейчас **не реализовано** (overkill для пилота).

---

## 9. Security

- Captive Portal `SensWifiSetup` **без пароля** (open AP).
- Плата **не маршрутизирует** трафик (только локально, 192.168.4.0/24).
- После настройки AP **гасится**, плата подключается к Wi-Fi сети.
- NVS credentials **зашифрованы** в ESP32 (по умолчанию).
- **Не оставлять AP открытым** дольше, чем нужно. Если забыли настроить — power cycle.

---

## 10. См. также

- [03-firmware.md](./03-firmware.md) — прошивка
- [10-electric-tz.md](./10-electric-tz.md) — ТЗ для электрика (установка)
- [05-restart-recovery.md](./05-restart-recovery.md) — если что-то упало
- [07-footguns.md](./07-footguns.md) — типичные грабли
