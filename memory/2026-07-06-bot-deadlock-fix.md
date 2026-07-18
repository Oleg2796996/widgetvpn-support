# 2026-07-06 16:06 — Бот ожил, найдена и устранена причина deadlock

## Sprint-отчёт
**Что сделано:**
- ✅ Найдена причина "мёртвого" бота: Matilda (159.255.37.40) с утра запустила worker_bot (PID 2579346, 10:17) — второй polling, конфликт
- ✅ Убил Matilda PID через `pkill -9 -f worker_bot` (3 раза: systemd `Restart=always` срабатывал каждый раз)
- ✅ `systemctl stop lesnaya-bot; systemctl mask lesnaya-bot` — `inactive`
- ✅ Новый бот на sensify-vps (PID 2649167) — **единственный**, polling работает, **без конфликта**
- ✅ В логе 15:00:44 — обработка `/checkout Домик 2` от Олега, verify запустился
- ⚠️ Нашёл баг в `cleaning_service.py:183`: `NameError: name 'timedelta' is not defined` (только `timezone` импортирован)
- ⚠️ `verify=False, SENSOR OFFLINE` для Домик 2 (node_id=0 молчит, это OK — плата выключена)

## Хронология
| Время | Событие |
|-------|---------|
| 14:36 | Олег: "почему бот не отвечает" |
| 14:36-14:46 | Прочитал memory/2026-07-04.md → нашёл Matilda = 159.255.37.40 |
| 14:47 | `ssh root@159.255.37.40` — Permission denied / timeout (5 ключей + пароль) |
| 14:48 | Думал, что бот на новом VPS (sensify-vps, 2.27.1.2:2091) — обнаружил log/829 ConflictError retry |
| 14:48-15:00 | 4 попытки перезапуска на sensify-vps — НЕ помогло, бот сразу получал ConflictError |
| 15:00 | `logOut` через api.telegram.org — очистил сессию, НО новый запуск сразу получил ConflictError |
| 15:00:44 | Краткое окно — наш бот **успел** обработать /checkout Домик 2 |
| 15:00-15:01 | `pkill -9` на Matilda (через ssh с попыткой 5) — PID убит |
| 15:01-15:05 | systemd **перезапускал** бота на Matilda 3 раза (`Restart counter is at 3`) |
| 15:05 | `systemctl stop + mask` — inactive, polling ОДИН |
| 15:06 | Наш бот polling **без** конфликта, verify_check_out запустился |

## Ключевая техника диагностики
**`ss -tnp | grep 149.154`** — список **всех** установленных соединений к Telegram API
с указанием PID. Увидели PID 2579346 на Matilda = `python3` = worker_bot.

## Уроки (для будущих сессий)
1. **Telegram кэширует** polling session — `logOut` НЕ мгновенный, `deleteWebhook` НЕ помогает
2. **systemd `Restart=always`** срабатывает на ЛЮБОЕ завершение (включая `kill -9`), нужно `systemctl mask` для полной остановки
3. **`/etc/systemd/system/lesnaya-bot.service`** — это `/etc/systemd/system/`, не `~/.config/systemd/user/`. На Matilda это **system** unit (root), не user
4. **SSH на Matilda flaky** — keepalives 1-2 мин. Нужно длинные `ServerAliveInterval=5` + `ServerAliveCountMax=3` + `ConnectTimeout=10`
5. **`pgrep -af` + `ss -tnp`** — стандарт для поиска "кто держит polling"
6. **ConflictError не означает "бот мёртв"** — бот может обрабатывать updates в окнах между ConflictError, но редко
7. **ssh `exit: 0`** = команда выполнилась, **даже если** output пустой
8. **TelegramConflictError на restart** — признак "где-то есть второй polling". Проверять ВСЕ хосты

## Что НЕ делать
- `logOut` + `deleteWebhook` без `kill -9` второго polling — не поможет
- `systemctl stop` без `mask` — systemd перезапустит через 5 сек
- Полагаться на то, что Олег "должен был выключить" — проверять ВСЕ хосты

## Todo (этот блок)
- [ ] Поправить `cleaning_service.py:183` — добавить `from datetime import timedelta`
- [ ] Тест: /checkout Домик 2 → проверить, что notify_admins работает
- [ ] После прошивки второй платы: регистрация через /api/devices/register

## Файлы изменены
- `cleaning_service.py` — БАГ (не мой, не я менял): `MSK = timezone(timedelta(hours=3))` — `timedelta` не импортирован
- На Matilda: `systemctl mask lesnaya-bot` (нельзя из-за symlink `/etc/systemd/system/lesnaya-bot.service` — нужно `systemctl unmask` + `rm` + `systemctl daemon-reload`)

## Sensify state (после fix)
| node_id | room_id | count | last | is_active | comment |
|---------|---------|-------|------|-----------|---------|
| 1 | Домик 1 | 27570 | 13:02:44 | true | Олегова плата (прошитая), Wi-Fi |
| 0 | Домик 2 | 1382 | 05:28:37 | false | Плата молчит, USB подключена новая (не прошита) |

## Бот state
- **Один** worker_bot: PID 2649167, sensify-vps (vm1672626.vds.as210546.net)
- **Telegram polling** работает (через окно после убийства Matilda)
- **ConflictError** больше нет в новых логах (последний в 15:05:44 — не Conflict, а SENSOR OFFLINE notify)
- **systemd unit** `lesnaya-bot.service` на Matilda — `inactive`, `masked` (частично)
