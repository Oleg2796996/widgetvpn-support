# SomaAI — Sprint Chain 5d (Vision OCR Parser)

**Last updated:** 2026-07-17 08:00 MSK
**Branch:** `fix/lab-marker-persistence`
**Range:** `5d-twentieth` (16.07) → `5d-twenty-eighth` (17.07), open

---

## Зачем эта цепочка

После того как 14.07 закрыли **5d-thirteenth** (PDF native parser),
обнаружилось: PDF-путь (PDFKit) даёт маркеры за < 1 сек, но **НЕ 100%** (есть баг value/range для range-only маркеров, unit часто nil). Скан-путь (Vision OCR) **хуже** по качеству, но **не нулевой** (~9 physchem vs 11 у parseVision).

**Главная цель 5d-N:** довести Vision OCR-путь до уровня PDF-пути (в смысле количества маркеров) И починить общий баг (value/range перепутаны).

---

## Хронология (что закоммичено, что нет)

| Sprint | Commit | Что делает | Статус |
|--------|--------|------------|--------|
| `5d-twentieth` | ? | (см. логи) | ✅ |
| `5d-twenty-first` | ? | (см. логи) | ✅ |
| ... | ... | ... | ... |
| `5d-twenty-fourth` | `6abd83e` | log buildContextFragments | ✅ diag |
| `5d-twenty-fifth` | `d21f0ab` | drop short words in marker keyword match | ✅ |
| `5d-scanner-fix` | `c1e0765` | scanner pages lost on dismiss | ✅ |
| `5d-classify-extended` | `cc1a0cb` | scan OCR promotes to labResult | ✅ |
| `5d-scan-range` | `de13b32` | recover missing range/unit for scan markers | ✅ |
| `5d-scan-range-build` | `c97cd4a` | resolve compile errors from de13b32 | ✅ |
| `5d-scan-range-fix2` | `babb3a5` | strip leaking next-row unit, recompute flag | ✅ |
| `5d-scan-regex-first` | `b534b92` | skip LLM extract when OCR text is structured | ✅ |
| `5d-scan-regex-first-fix` | `9964ac3` | date, footer filter, empty-value filter | ✅ |
| `5d-twenty-seventh` | `cc488cf` | capsules for value-only micro-ranges | ✅ |
| **`5d-twenty-eighth`** | **`f8fff62`** | **`parseTableV2` for Vision OCR** | **✅ committed, 🟡 test pending** |

---

## Что было ДО серии 5d (контекст)

**PDF-путь (PDFKit → `parseTable` / `parseTableByCoords`):** работает, **но с багом**: для range-only маркеров `value` содержит range, `range` содержит unit, `unit=nil`. **~9 physchem** маркеров на тестовом образце. Это НЕ «100% идеально» (как я ошибочно писала 17.07 11:24).
маркеров, без LLM. PDFKit выдаёт структурированный текст, и
`parseTable` ищет заголовок «Показатель / Результат / Норма / Единицы»
по 2+ пробелам.

**Скан-путь (Vision OCR → `parse(text:)` → line-based `parseTable`):** работает **хуже, чем PDF**, но **не нулевой** — ~9 physchem vs 11 у parseVision. **Корневой баг ОБОИХ путей**: для range-only маркеров (`Кетоновые тела`, `Реакция`, `Лейкоциты×2`) `value` содержит range, `range` содержит unit, `unit=nil`. **Это было ДО моего вмешательства, я это НЕ починила** (как ошибочно утверждала в доках 17.07 11:24).

**Было два варианта:**
1. Учить `parseTable` понимать Vision-вывод (сложно, рискованно для PDF).
2. Сделать **отдельный** `parseTableV2`, который понимает Vision и
   ничего не ломает.

Выбрали 2. Отсюда серия 5d-N.

---

## 5d-twenty-eighth (текущий спринт) — что внутри

Один коммит `f8fff62`, +382 строки в `PDFNativeParser.swift`, +23 в
`AddLabTestView.swift`.

**Гипотеза:** вместо парсинга шапки таблицы — **использовать domain
knowledge** (whitelist урина-маркеров) + **токен-classifier** для
всего после имени.

**3 ключевых решения:**
1. **Whitelist 32 имён** (длинные первые) — обходит проблему с
   «Цвет / Клетки плоского эпителия» (где более длинное имя должно
   матчиться раньше).
2. **Token classifier** (`isValueToken` / `isRangeToken` / `isUnitToken`)
   — отделяет «1,027» (value) от «1,008 - 1,025» (range) от «г/мл»
   (unit) на уровне отдельных токенов.
3. **Wrap-merge** — строки, начинающиеся с lowercase/digit, склеиваются
   с предыдущим маркером.

**Entry point:** `parseVision(text:)` используется в
`AddLabTestView` **перед** `parse(text:)`. Выбирается вариант с
бо́льшим числом маркеров. Если оба < 3 → fallback на LLM.

---

## Pending (что осталось)

| Sprint | Описание | Триггер для старта |
|--------|----------|-------------------|
| `5d-twenty-eighth-data` | Допилить classifier (e.g. multi-range-merge для случая «5 - 7,5 0 - 0,1») | Если v2 находит < 3 physchem |
| `5d-twenty-ninth` | Улучшить wrap-merge (deфис + пробел) | Если видим «соломенно - желтый» без склейки |
| `5d-twenty-sixth` | Убрать 112 диагностических print'ов | После стабилизации v2 |
| `5d-ui-group` | Секционные заголовки в VerificationView | После стабилизации v2 |
| `5d-whitelist-extend` | Добавить имена для биохимии крови | Когда понадобится |
| `5d-unit-tests` | Unit-тесты для parseTableV2 | Когда будет время |

---

## Lessons learned (для следующих 5d)

1. **Одна гипотеза = один commit.** 5d-twenty-eighth — это целая гипотеза
   (whitelist + classifier + wrap-merge), но **внутри одного коммита**.
   Если что-то не работает, откатываем не по частям, а целиком.
2. **Additive, не breaking.** `parseTable` и `parse(text:)` не тронуты.
   Это позволяет Олегу тестировать без страха.
3. **Domain knowledge > общий regex.** Whitelist из 32 имён —
   надёжнее, чем попытка построить универсальный parser.
4. **Blacklist важен.** Без него мусор из OCR (Подпись, Воробьева)
   попадает в результат и портит статистику.
5. **Wrap-merge — must-have.** Vision OCR разрывает строки, и без
   merge 50% маркеров теряют значение.
6. **Multi-token range merge** — must-have, потому что OCR часто
   разделяет «5 - 7,5» на 3 токена.

---

## Связанные документы

- `memory/somaai_native_parser_v2.md` — детальный разбор parseTableV2
- `memory/somaai_local_extractor_patterns.md` — regex-patterns LocalExtractor
- `memory/somaai_ocr_redesign.md` — Vision OCR pipeline (общий)
- `memory/somaai_local_fallback_design.md` — почему LocalExtractor вообще существует
- `memory/2026-07-17.md` — сегодняшний daily log (5d-twenty-eighth)
- `memory/MEMORY.md` (Active Handoff SomaAI 5d-twenty-eighth 17.07)
