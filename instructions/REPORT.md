## 🌲 Готово — 2 PDF-инструкции сделаны

### 📂 Файлы
```
/home/oleg/.openclaw/workspace/instructions/
├── lesnaya-instrukciya-rabotnik.pdf   (480 KB, 4-5 стр)
├── lesnaya-instrukciya-admin.pdf      (428 KB, 6-7 стр)
├── worker.html                         (исходник)
├── admin.html                          (исходник)
└── screens/                            (11 скринов)
```

### 📖 Что внутри

**Инструкция РАБОТНИКА** (зелёный бренд, для Ивана):
- Что за бот и зачем
- Главное меню
- Заселение гостя (с картинками)
- Выселение гостя (с картинками)
- Уборка (4 экрана: задача → принята → меню → таймер)
- Статистика, частые вопросы

**Инструкция АДМИНА** (синий бренд, для тебя):
- Всё что у работника +
- Таблица всех 14 команд
- Панель домов (ручное управление, с картинкой)
- /pending — залипшие уборки (с картинкой и кнопками «Завершить/Пропустить»)
- Описание 5 команд текстом (/addworker, /add_admin, /admin_codes, /delworker, /reactivate)
- Мониторинг, troubleshooting

### 🛠 Технические нюансы
- Установил `weasyprint` (не Playwright, тот требовал libnspr4 без sudo)
- Поставил `fonts-noto-color-emoji` в ~/.fonts/ — все эмодзи 🌲🚪🔑🧹✅ отображаются
- HTML-исходники рядом с PDF — можно править и перегенерить командой:
  ```bash
  cd /home/oleg/.openclaw/workspace/instructions
  weasyprint worker.html lesnaya-instrukciya-rabotnik.pdf
  weasyprint admin.html  lesnaya-instrukciya-admin.pdf
  ```

### 📥 Как отдать Ивану
- Скачай `lesnaya-instrukciya-rabotnik.pdf` и перешли ему в WhatsApp
- Или положи в шареную папку (Google Drive / Telegram-канал)

### ⏸ Что НЕ сделал (по правилам 12:55)
- Не правил `pilot-docs/`, `TOOLS.md`, `MEMORY.md`
- Не делал git push
- Записал в `memory/2026-07-17.md` (только append)

Если что-то поправить в HTML — скажи, пересоберу.
