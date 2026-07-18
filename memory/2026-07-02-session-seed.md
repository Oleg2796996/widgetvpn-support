# Session Seed — 2026-07-02 (worker bot deploy handoff)

## Контекст
Только что завершили деплой Worker Bot «Лесная сказка» на VPS Frankfurt (159.255.37.40).
Бот `@WorkerControlSAI_bot` ЗАПУЩЕН и работает в polling режиме, БД подключена.

## Текущий статус
- ✅ VPS: `root@159.255.37.40` (vm4094285.firstbyte.club, Ubuntu 24.04, 768 MB RAM + 512 MB swap)
- ✅ Бот: PID 2224401, Active (running), Memory 70 MB
- ✅ Telegram API: getMe отвечает OK (id=8852607463)
- ✅ Polling работает: «Run polling for bot @WorkerControlSAI_bot»
- ✅ БД: `/opt/lesnaya-skazka-bot/data/sensify.db` (62 MB скопирована с HP)
- ✅ Systemd: `/etc/systemd/system/lesnaya-bot.service` (auto-restart, MemoryMax=200M)

## Что нужно сделать СРАЗУ при следующем сообщении от Олега
1. Если Олег скажет «всё работает» / «/start ответил» / подобное → Block 4 закрыт.
   Закрыть с кратким отчётом, переходить к Block 5 (API endpoints + ENV BRAND_NAME).
2. Если Олег скажет «не работает» / «ошибка» / покажет traceback →
   Читать `/opt/lesnaya-skazka-bot/logs/bot.err.log` через SSH.
3. Если просто продолжит разговор → уточнить smoke test статус.

## SSH доступ
- Ключ: `/home/oleg/.ssh/id_matilda_vps_eu` (chmod 600)
- Команда: `ssh -i /home/oleg/.ssh/id_matilda_vps_eu -o StrictHostKeyChecking=no root@159.255.37.40 '...'`
- ⚠️ НЕ использовать placeholder `***` — это приводит к `Identity file not accessible`.
- ⚠️ НЕ использовать `BatchMode=yes` с systemctl — падает на hostname warning.

## Сервисы и пути на VPS
```
/opt/lesnaya-skazka-bot/
├── .venv/                       (Python 3.12 venv)
├── collector/
│   ├── __init__.py
│   ├── worker_bot.py            (главный)
│   ├── database.py
│   ├── cleaning_models.py
│   ├── cleaning_service.py
│   ├── sensor_verifier.py
│   ├── activity_engine.py
│   ├── presence_filter.py
│   ├── sensors_config.json
│   └── config.py
├── data/sensify.db              (62 MB)
├── logs/bot.out.log              (пустой - stdout идёт в journal)
└── logs/bot.err.log              (только INFO сейчас)

/etc/lesnaya-skazka-bot.env       (TOKEN, USERNAME, DB_PATH, chmod 600)
/etc/systemd/system/lesnaya-bot.service
/swapfile                        (512 MB)
```

## Токен (НЕ показывать в чат, НЕ в MEMORY)
- Хранится: `/home/oleg/.openclaw/workspace/secrets/telegram-bot.env` + `/etc/lesnaya-skazka-bot.env`
- Bot: `@WorkerControlSAI_bot` (id=8852607463)
- Username hint: `WorkerControlSAI_bot`

## Что УЖЕ сделано в Block 4
- ✅ VPS Франкфурт: apt + venv + systemd + swap
- ✅ Файлы бота скопированы (worker_bot, database, cleaning_models, cleaning_service, sensor_verifier, activity_engine, presence_filter, sensors_config)
- ✅ Токен скопирован и env vars настроены (включая SENSIFY_DB_PATH)
- ✅ Systemd unit с MemoryMax=200M, Restart=always
- ✅ Swap 512 MB для защиты от OOM
- ✅ БД sensify.db (62 MB) скопирована
- ✅ Бот запущен, polling работает, БД доступна

## Что НЕ сделано (Block 5+)
- Block 5: API endpoints `/api/skazka/*` + ENV `SENSIFY_BRAND_NAME=Лесная сказка` + `SENSIFY_PUBLIC_URL=https://sensify.duckdns.org/skazka/`
- Block 6: UI «Лесная сказка» (Glass v2 design, всё сразу: timeline + KPI + map + anomalies)
- Block 7: E2E тест с Игорем
- Block 8: Deploy + auto-recovery

## Lessons (сохранить для будущих деплоев)
1. **ssh-copy-id от MacBook** — единственный надёжный способ передать ключ (sshpass не работает из sandbox OpenClaw)
2. **placeholder `***` в SSH_KEY** — НЕ работает, нужен ПОЛНЫЙ путь
3. **BatchMode=yes + systemctl** — падает с "hostname contains invalid characters" (warning systemd, не критично)
4. **DB_PATH в cleaning_models и config** — управляется через env `SENSIFY_DB_PATH`, без него падает на `sqlite3.OperationalError: unable to open database file`
5. **>> в bash heredoc без newline** — дописывает к предыдущей строке (нужно `printf` или полный rewrite)
6. **`***` в bash без одинарных кавычек** — bash glob, syntax error. Всегда оборачивать в `'***'`
7. **OOM на VPS 768 MB** — для бота на aiogram нужно ~150-200 MB, ОБЯЗАТЕЛЬНО swap (минимум 256 MB, лучше 512 MB)
8. **Telegram bot from VPS EU** — латентность к api.telegram.org минимальная (~5-10 ms), polling работает стабильно

## Файлы для следующей сессии
- `/home/oleg/.openclaw/workspace/memory/2026-07-02.md` (полный лог дня)
- `/home/oleg/.openclaw/workspace/MEMORY.md` (Active Handoff наверху)
- `/home/oleg/.openclaw/workspace/memory/2026-07-02-session-seed.md` (этот файл)
- `/home/oleg/.openclaw/workspace/tmp/full_deploy.sh` (скрипт деплоя, использовался в процессе)
- `/home/oleg/.openclaw/workspace/tmp/lesnaya_bot.service` (systemd unit)
- `/home/oleg/.openclaw/workspace/secrets/telegram-bot.env` (TOKEN, chmod 600)
- `/home/oleg/.ssh/id_matilda_vps_eu` (SSH ключ к VPS, chmod 600)