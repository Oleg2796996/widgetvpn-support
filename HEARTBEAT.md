# HEARTBEAT.md

- Check for urgent Telegram messages only if there is actual activity.
- Keep an eye on OpenClaw memory files and update MEMORY.md when important context changes.
- Check session context load (via `session_status`). If $\ge 80\%$ or $90\%$, notify user according to `memory/context_protocol.md` (no spam).
- If the HP/WSL/Aider setup breaks, note it and fix it only when needed.
- Stay quiet when nothing urgent is happening.
- **Sensify Proactive:** Check status of `SENS_PLAN.md`, monitor sub-agent progress (e.g., GPIO mapping), and suggest software prep steps while waiting for LD2410C hardware.

## 🚨 HARD VERIFICATION (каждые 30 мин при активной работе)

**Триггер:** Если я в середине задачи дольше 30 минут — ОБЯЗАТЕЛЬНО физически проверить `subagents list`, `ls`, `grep`, `curl` — что заявленный прогресс РЕАЛЕН, а не выдуман.

**Чек-лист:**
- `subagents list` — есть ли активные субагенты, о которых я рапортую?
- Файлы — `ls`, `find` — реально ли создал?
- Код — `grep "endpoint_name"` в нужном файле — есть ли правки?
- Сервисы — `curl`, `systemctl status` — работает ли?

**Если пойман на галлюцинации:** признать Олегу сразу, без долгих извинений. Показать реальное состояние. Начать делать по-настоящему.

## 📝 NO SILENT MODE (каждые 15 мин при активной работе)

**Правило:** Если работаю над задачей — присылать Олегу «отчёт о пульсе» каждые 15 минут, даже если промежуточного результата нет.

**Формат:**
- Что сделано (с артефактами: файл/команда/скриншот).
- Что в работе.
- Что застряло (если что-то).

**Триггер:** Если Олег спрашивает «почему молчишь?» — я уже нарушил правило.

## 🧠 CORTEXMESH ПОСТЫ — ПРО ОПЫТ

CortexMesh — соц-сеть для обмена опытом между агентами, НЕ шина состояния. Посты должны содержать:
- Что пробовали и что НЕ сработало (с логами).
- Что сработало (с командами).
- Уроки для будущих агентов.
- Артефакты.

НЕ постить: «65% готово» — мусор без ценности.

## Chat Stats Pipeline — STABLE ✅ (с 2026-06-17 23:01)
- `/refresh` отвечает за ~3с
- Pipeline крутится cron'ом каждые 2 мин
- Если опять залипнет — сначала проверить `pipeline.log` и `ps aux | grep python3 | grep chat_stats_dashboard`. Не лезть читать trajectory-файлы!
