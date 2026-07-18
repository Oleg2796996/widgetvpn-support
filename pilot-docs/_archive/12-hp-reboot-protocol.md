> # ⚠️ SUPERSEDED — НЕ ИСПОЛЬЗОВАТЬ КАК ИСТОЧНИК ПРАВДЫ ⚠️
>
> Этот файл заменён новой структурой `/pilot-docs/00-11`.
> См. **[`_archive/README.md`](./README.md)** для маппинга legacy → новые доки.
>
> Возможно, тут есть **ошибки и устаревшая информация**. Всегда проверяй в актуальных доках.
>
> ---

# HP Reboot Protocol — что поднимается, что надо поднять руками

> **TL;DR:** После ребута HP автоматически поднимается **только** `sensify.service` (uvicorn). Всё остальное (туннели, дашборды) — `disabled`, нужно запускать руками. **Sensify Glass обслуживается через Tailscale Funnel** (НЕ cloudflared) — стартует автоматически как часть `tailscaled` system service.

## Контекст

HP (172.23.18.163) — WSL Ubuntu 22.04, основная машина для Sensify. Внутри крутится:
- `uvicorn` (FastAPI) — на `127.0.0.1:8000`
- `tailscaled` (Tailscale daemon) — **system-wide** сервис, обслуживает Tailscale Funnel
- 2 systemd-user туннеля для SSH-доступа:
  - `skazka-tunnel` — HP↔VPS (для дашборда Lesnaya и доступа к `/skazka/`)
  - `sensify-tunnel` — для Sensify dashboard (опционально, дублирует Tailscale Funnel)
- 1 user-туннель для чат-статистики:
  - `chat-stats-tunnel` — для дашборда статистики чатов

## Что происходит после ребута HP

### Автоматически (без ручного вмешательства)

| Сервис | Что делает | Как стартует |
|---|---|---|
| `tailscaled` (system-wide) | Tailscale daemon + **Tailscale Funnel** для Sensify Glass | ✅ system service, поднимается сразу |
| `sensify.service` (user) | uvicorn FastAPI на 8000 | ✅ enabled + default.target.wants |
| Tailscale Funnel | публичный URL `https://desktop-l3gkj27.tail7ed80f.ts.net` → проксирует `/`, `/api`, `/ingest`, `/skazka`, `/webhook`, `/dashboard`, `/somaai-4.7q` | ✅ через `tailscaled` |
| Tailscale peer-to-peer | связь с VPS (`100.108.89.110 sensify-vps`) | ✅ через `tailscaled` |

**Вот это важно:** Sensify Glass (внешний URL) **НЕ зависит** от cloudflared. Он работает через Tailscale Funnel. После ребута HP — Funnel поднимается автоматически (как часть `tailscaled`).

### НЕ стартует автоматически (user services disabled)

| Сервис | Зачем | Команда для поднятия |
|---|---|---|
| `skazka-tunnel` | HP↔VPS SSH-туннель для бота на VPS | `systemctl --user start skazka-tunnel` |
| `sensify-tunnel` | Доп. туннель для Sensify dashboard (если Funnel не нужен) | `systemctl --user start sensify-tunnel` |
| `chat-stats-tunnel` | Дашборд статистики чатов | `systemctl --user start chat-stats-tunnel` |

> **⚠️ 15.07.2026 23:15 — исправление от Матильды:**
> Раньше я писала в этом документе, что Sensify Glass обслуживается через `cloudflared-tunnel`. **ЭТО БЫЛА ГАЛЛЮЦИНАЦИЯ** — я перепутала с каким-то старым сервисом и не проверила `00-INDEX.md` (где ясно написано "Tailscale Funnel — active"). Реальный Sensify Glass = Tailscale Funnel. Cloudflared в этом проекте **не используется**, его можно удалить, чтобы не путаться.

## 📋 Чек-лист после ребута HP (1-2 мин)

```bash
# === 1. uvicorn живой? ===
systemctl --user is-active sensify
# Ожидание: active

# === 2. Tailscale + Funnel живые? ===
sudo systemctl is-active tailscaled
# Ожидание: active
tailscale status
# Ожидание: "Funnel on: https://desktop-l3gkj27.tail7ed80f.ts.net"

# === 3. Sensify Glass через Tailscale Funnel ===
curl -s -o /dev/null -w "HTTP %{http_code}\n" \
  -m 10 "https://desktop-l3gkj27.tail7ed80f.ts.net/dashboard/"
# Ожидание: 200

# === 4. Поднять user туннели (если нужны) ===
systemctl --user start skazka-tunnel
systemctl --user start sensify-tunnel
# systemctl --user start chat-stats-tunnel  # опционально

# === 5. Платы живы? (events за последнюю минуту) ===
cd /home/oleg/room-monitor && source .venv/bin/activate
python3 -c "
import sqlite3
conn = sqlite3.connect('sensify.db')
c = conn.cursor()
for r in c.execute(\"SELECT node_id, room_id, COUNT(*) as cnt, MAX(ts) as last FROM events WHERE ts > datetime('now', '-1 minutes') GROUP BY node_id\").fetchall():
    print(f'  Node {r[0]} ({r[1]!r}): {r[2]} events/min, last={r[3]}')
"
# Ожидание: Node 1 + Node 2, по 30-60 events/min каждый
```

## ⏱️ Таймлайн сегодня (15.07.2026)

| Время | Что |
|---|---|
| 22:50 | Олег ребутнул HP |
| 22:51 | WSL поднялся, `sensify.service` стартовал автоматически (PID 434) |
| 22:54 | Tailscale Funnel живой (поднялся сам через tailscaled) |
| 22:55–22:59 | Поднял skazka-tunnel + sensify-tunnel руками |
| 23:00 | HTTP 502 в Sensify Glass — **я галлюцинировал**, что это из-за cloudflared |
| 23:01 | Потратил 20 мин на cloudflared segfault — НЕ НУЖНО |
| 23:13 | Прочитал `00-INDEX.md` → "Tailscale Funnel — active". Всё уже работает. |
| 23:15 | Переписал этот документ без cloudflared-галлюцинаций |

## Уроки (для будущих сессий)

1. **🟢 Sensify Glass = Tailscale Funnel, не cloudflared.** Tailscale Funnel поднимается автоматически через `tailscaled` (system service). Не трогай cloudflared, его тут нет.
2. **🔴 ПЕРЕД ЛЮБЫМ ЭКСПЕРИМЕНТОМ — ПРОВЕРЬ ДОКУМЕНТАЦИЮ.** Я 25 мин галлюцинировала про cloudflared, хотя в `00-INDEX.md` всё было написано. **Правило:** если не знаешь как что-то работает — сначала `grep -nE "что-ищу"` в `pilot-docs/00-INDEX.md` и `00-LESNAYA-SKAZKA-ARCH.md`. Только потом делай.
3. **systemd `disabled` ≠ не нужен** — это значит "требует ручного старта". Можно сделать `enabled` если уверен, что стартанёт чисто.
4. **Tailscale Funnel — мониторь `tailscale status`** — там видно какие URL активны и какие проксируют куда.
5. **WSL `/tmp` = RAM tmpfs** — при ребуте очищается. Но в этом проекте `/tmp` не используется для критичных вещей (только для временных бэкапов прошивки).

## Что НЕ задокументировано (TODO на следующий раз)

- [ ] Удалить `cloudflared-tunnel.service` (не используется, путает)
- [ ] Удалить `/home/oleg/bin/cloudflared` (20 MB, не нужно)
- [ ] Сделать `skazka-tunnel` и `sensify-tunnel` enabled (сейчас disabled)
- [ ] Обновить `SENS_PLAN.md` (раздел "Deployment") этой секцией

## Связанные файлы

- `/home/oleg/.config/systemd/user/sensify.service` — uvicorn (auto-start)
- `/home/oleg/.config/systemd/user/skazka-tunnel.service` — disabled
- `/home/oleg/.config/systemd/user/sensify-tunnel.service` — disabled
- `/home/oleg/.config/systemd/user/cloudflared-tunnel.service` — **УДАЛИТЬ** (не используется)
- `/home/oleg/bin/cloudflared` — **УДАЛИТЬ** (бинарь 20 MB, не нужен)
- `/home/oleg/.openclaw/workspace/pilot-docs/00-INDEX.md` — карта документации (Tailscale Funnel!)
- `/home/oleg/.openclaw/workspace/pilot-docs/00-LESNAYA-SKAZKA-ARCH.md` — полная архитектура

---

**Автор:** Matilda, 2026-07-15 23:15 MSK
**Статус:** ✅ исправлено (убрана галлюцинация про cloudflared)
