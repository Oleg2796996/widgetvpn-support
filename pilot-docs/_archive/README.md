# _archive — устаревшие доки (НЕ КАНОН)

> **Все эти доки заменены новой структурой 00-11 в `/pilot-docs/`.**
> Оставлены здесь для **истории и reference**, но НЕ использовать как источник правды.
> Если что-то в новых доках кажется неправильным — **сначала** проверь, нет ли более свежей информации в `00-11`.

## Маппинг legacy → новые доки

| Legacy файл | Заменён на |
|---|---|
| `00-LESNAYA-SKAZKA-ARCH.md` (v4.0, 12.07) | `../02-architecture.md` (полностью) |
| `01-status.2026-07-12.bak` | `../01-status.md` (полностью) |
| `02-elektric-tz.md` | `../10-electric-tz.md` |
| `04-admin-manual.md` | `../08-admin-manual.md` |
| `05-worker-manual.md` | `../09-worker-manual.md` |
| `06-captive-portal.md` | `../11-captive-portal.md` |
| `09-architecture-mac-as-guid.md` (14.07) | `../02-architecture.md` § 2 |
| `09-post-vps-reinstall-2026-07-12.md` | `../02-architecture.md` § 3 |
| `10-PROJECT-REFERENCE.md` (15.07) | `../01-status.md` (TL;DR) + `../02-architecture.md` (структура) |
| `11-flash-golden-firmware.md` (15.07) | `../03-firmware.md` (полностью) |
| `12-hp-reboot-protocol.md` (15.07) | `../05-restart-recovery.md` (полностью) |
| `13-current-architecture.md` (15.07, 43 KB) | `../02-architecture.md` (полностью) |
| `ld2410-lesnaya-golden-build-v6.1.md` (12.07) | `../03-firmware.md` (полностью) |

## Известные ошибки в legacy доках

- `13-current-architecture.md`:
  - ❌ Утверждал, что "OpenClaw gateway" на VPS. **НЕ ТАМ** (он на HP).
  - ❌ Утверждал, что `/api/houses` endpoint есть. **404**.
  - ❌ §3.3 SensorVerifier "applied on VPS" — частично неверно.
- `09-post-vps-reinstall-2026-07-12.md`:
  - ❌ Устарели все ссылки на старый IP/порт (теперь 2.27.1.2:2091, Tailscale 100.108.89.110).
- `10-PROJECT-REFERENCE.md`:
  - ❌ Говорил, что OpenClaw gateway на VPS — неверно.
  - ❌ SQLite PRAGMA "не зашито" — это так и осталось (pending).

**При обнаружении новых ошибок** — записать сюда.
