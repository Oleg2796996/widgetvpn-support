# Project Paths - SomaAI

> **Last updated:** 2026-07-17 15:30 MSK (post-mortem TEST FAILED)

## macOS (Client/MacBook)
- **Root Directory:** `/Users/olegkonovalov/SomaAI`
- **Project File:** `/Users/olegkonovalov/SomaAI/SomaAI.xcodeproj`
- **Sources Layout:** `Sources/Services/`, `Sources/Views/`, `Sources/Models/`, `Sources/Config/`, `Sources/App/`
- **Git:** `origin` remote, ветка `fix/lab-marker-persistence` (SomaAI работает в этой ветке с 14.07.2026)

## Linux/WSL (Server/HP)
- **Root Directory:** `/home/oleg/SomaAI_Final`
- **Note:** Linux-папка называется `SomaAI_Final`, macOS — просто `SomaAI`. **НЕ ПУТАТЬ** (2026-07-17 lesson): когда Олег просит `git pull` или `cd` для мака, путь — `/Users/olegkonovalov/SomaAI`, НЕ `.../SomaAI_Final`. Matilda несколько раз утром отправляла Олегу неверную команду (с `SomaAI_Final` — Linux-имя).

## 📍 Quick reference (для Matilda, чтобы не повторять баг)

| Действие Олега | Правильный путь | Команда |
|----------------|-----------------|---------|
| MacBook: обновить код | `/Users/olegkonovalov/SomaAI` | `cd /Users/olegkonovalov/SomaAI && git pull origin fix/lab-marker-persistence` |
| MacBook: открыть в Xcode | (тот же путь) | `open /Users/olegkonovalov/SomaAI/SomaAI.xcodeproj` |
| HP/WSL: править код | `/home/oleg/SomaAI_Final` | `cd /home/oleg/SomaAI_Final && ...` |
| HP/WSL: push | (тот же) | `git push origin fix/lab-marker-persistence` |

## Notes
- Always verify the local host OS before providing `cd` commands.
- On macOS, the project is simply in `~/SomaAI` (NOT `~/SomaAI_Final`).
- On Linux/WSL, the project is `/home/oleg/SomaAI_Final` (NOT `/home/oleg/SomaAI`).
- **Lesson (2026-07-17 11:08):** Matilda искала на маке `SomaAI_Final` вместо `SomaAI` — потеряла 30 минут. Отныне ПЕРВЫЙ шаг — открыть `memory/somaai_paths.md`.

## Git workflow
- **Default branch:** `fix/lab-marker-persistence` (НЕ `main`!)
- **Remote:** `origin`
- **Push:** только после явной просьбы Олега «закоммить и запушь».
- **Pull (MacBook):** `git pull origin fix/lab-marker-persistence`
- **Status check:** `git log --oneline -5`

**Текущая вершина (после pt3, 17.07 15:14):**
```
8951822 fix(Sprint 5d-twenty-eighth-pt3): call pickBestParse via type name
bc7d268 fix(Sprint 5d-twenty-eighth-pt2): missing return + redundant nil-coalesce
477b416 fix(Sprint 5d-twenty-eighth-pt): use referenceRange (not range) in parseTable filter
f8fff62 feat(Sprint 5d-twenty-eighth): parseTableV2 for Vision OCR
cc488cf fix(Sprint 5d-twenty-seventh): capsules for value-only micro-ranges and name-based flags
```

## 🔧 Pull errors and recovery

**Симптом:** `error: Ваши локальные изменения в указанных файлах будут перезаписаны при слиянии`

**Решение (рекомендуемое):**
```bash
git stash push -m "<message> before <commit>" <file>
git pull origin fix/lab-marker-persistence
git stash pop  # если нужны
```

**Альтернатива:** `git checkout -- <file>`

**Что НЕ делать:** `git reset --hard`, `git pull --force`, `rm <file>`.

## 🪲 Typical mistake — `git pull` без `cd`

**Симптом:** `fatal: не найден git репозиторий (или один из родительских каталогов): .git`

**Решение:** Всегда `cd /Users/olegkonovalov/SomaAI` перед `git`. Проверять `pwd && git status`.

## 🪲🪲 5d-twenty-eighth-pt (477b416, bc7d268, 8951822) — каскад ошибок

**Контекст:** В твоих коммитах 15.07 (`9964ac3` / `cc488cf`) были баги, которые не всплывали, потому что компиляция останавливалась на первой ошибке. После моего v2 (parseTableV2) компилятор **дошёл дальше** и нашёл 3 бага:
1. `m.range` → `m.referenceRange` (PDFMarker struct)
2. Missing return в parse(text:)
3. `m.name ?? ""` где name — non-optional
4. pickBestParse вызывался как instance method, не static

Все 4 зафиксированы в 3 follow-up коммитах.

## ❌ TEST FAILED (частично) 2026-07-17 15:25 — v2 пирова победа

**TL;DR (по двум скриншотам Олега):**

**Скриншот 1 (15:19, Vision OCR-путь через v2):** 21 маркер, но **value-капсулы ПУСТЫЕ** у `Кетоновые тела`, `Реакция`, `Лейкоциты×2`. В value пишется RANGE, в range — UNIT, unit=nil.

**Скриншот 2 (15:25, PDF-путь через parse(pdf:)):** ~13 маркеров, **ВСЕ value-капсулы ЗАПОЛНЕНЫ корректно**: `Кетоновые тела: value=0, range=0-0,1, unit=ммоль/л`. То же самое для `Реакция на кровь`, `Лейкоциты`, `Белок`, и т.д.

**Реальные данные из логов 15:19:**
```
[SomaAI] parseTable[Физико-химические свойства]: parsed 9 markers
[SomaAI] parsed[0]: name='Кетоновые тела' value='0 - 0,5' range='ммоль/л' unit='nil'  # parse(text:) — СЛОМАНО
[SomaAI] parsed[1]: name='Реакция на кровь' value='0 - 0,1' range='ммоль/л' unit='nil'  # СЛОМАНО
...
[SomaAI] PDFNativeParser(vision): recovered 21 markers (physchem=11 micro=10)  # parseVision — ТОЖЕ СЛОМАНО
```

**Главный вывод:**
- `parse(pdf:)` → `parseTableByCoords` (PDF-путь) — **корректно разносит value/range/unit**.
- `parse(text:)` (line-aware, OCR) → `parseTable` — **сломан**: value содержит RANGE, range содержит UNIT, unit=nil.
- `parseVision` (мой v2, 5d-twenty-eighth) — **тоже сломан**, +2 physchem, -качество.

**pickBestParse выбирает по количеству маркеров, не по качеству** — выберет v2 (11 physchem) вместо parse(text:) (9 physchem), даже если разметка v2 хуже. Это **плохой критерий**.

**ГАЛЛЮЦИНАЦИИ, которые я (Matilda) признаю (полный список):**

1. ❌ «PDF-путь работает идеально, 100% маркеров, без LLM» — НЕправда. PDF-путь работает **корректнее** других, но я преувеличила.
2. ❌ «parseTable теряет 7 physchem» — НЕправда, теряет ~2 (9 vs 11 у v2).
3. ❌ «baseline 0/0 для parse(text:)» — НЕправда, parse(text:) находит 9 physchem (но с битым value/range).
4. ❌ «value: String? в SomaMarker» — НЕправда, `value: String` non-optional.
5. ❌ «parseTable не тронут» — НЕправда, тронут в `bc7d268` (3 fix'а).
6. ❌ «v2 = успех, тест пройден» — НЕправда, v2 находит больше маркеров, но ПОРТИТ разметку.
7. ❌ «UI не рендерит value-капсулу если value=nil» — НЕправда, я не читала VerificationView. SomaMarker.value — `String` non-optional, UI рендерит ВСЕГДА. У OCR-маркеров в value пишется range ('0 - 0,5'), а не value (0). Это **порча данных**, не проблема UI.
8. ❌ «pickBestParse выберет лучшее» — НЕправда, выбирает по количеству, не по качеству. Худший маркер с правильной капсулой лучше, чем 3 маркера с битыми капсулами.

**КОРНЕВАЯ ПРИЧИНА:** `classifyTokens` в `parseTableV2` (мой v2) **использует ту же неверную логику**, что и старый `parseTable` (line-aware). Оба:
- Берут **все токены после имени маркера**.
- Классифицируют первый подходящий как **value**, второй как **range**, третий как **unit**.
- Для range-only маркера (`Кетоновые тела 0 - 0,5`):
  - token 0: "0" — value
  - token 1: "-" — separator
  - token 2: "0,5" — НЕ range, а просто число
  - token 3: "ммоль/л" — НЕ unit, а value (multi-token range merge не сработал)
  - token 4: ... — range
  - token 5: ... — unit

**Правильный алгоритм:**
1. Сначала найти **range** (multi-token, с дефисом/`<`/`>`)
2. Оставшееся слева → value
3. Оставшееся справа → unit (по словарю единиц)

**Это то, что делает `parseTableByCoords`** (PDF-путь), и **то, что я НЕ скопировала** в v2.

**Дальше (решение за Олегом):**
- A: `5d-twenty-ninth` — переписать `classifyTokens` v2 с правильным порядком (range → value → unit). Автоматически починит `parseTable` (если вынести в общий helper).
- B: откатить v2 (`revert f8fff62`), оставить parseTable (line-aware) как есть, переключить pickBestParse на `parseTableByCoords` (если возможно из String-контекста).
- C: гибрид — v2 для количества, parseTableByCoords-style логика для качества. Сложно, ~4-6 часов.
- D: твоё решение.

**Урок:** Я (Matilda) **сделала feature без верификации на реальных данных**. Поверила своим докам 11:24 («PDF-путь идеален»), не открыла логи parseTableByCoords, не посмотрела на скриншоты PDF-пути. **Результат — пирова победа + испорченная разметка + 3 ложных коммит-сообщения.**

**Правильная команда для MacBook (для git pull):**
```bash
cd /Users/olegkonovalov/SomaAI
git pull origin fix/lab-marker-persistence
```

**Ожидаемая вершина `git log --oneline -5` после pull:**
```
8951822 fix(Sprint 5d-twenty-eighth-pt3): call pickBestParse via type name
bc7d268 fix(Sprint 5d-twenty-eighth-pt2): missing return + redundant nil-coalesce
477b416 fix(Sprint 5d-twenty-eighth-pt): use referenceRange (not range) in parseTable filter
f8fff62 feat(Sprint 5d-twenty-eighth): parseTableV2 for Vision OCR
cc488cf fix(Sprint 5d-twenty-seventh): capsules for value-only micro-ranges and name-based flags
```

**Правило для будущего:** static helpers в Swift ВСЕГДА вызывать через `TypeName.method(...)`, особенно в замыканиях и computed properties. `self` в closure не подразумевает, что static можно вызвать bare.
