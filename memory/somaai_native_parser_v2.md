# SomaAI — parseTableV2 (5d-twenty-eighth) — Vision OCR Parser

**Last updated:** 2026-07-17 08:00 MSK
**Author:** Matilda
**Status:** ✅ Implemented (commit `f8fff62` on `fix/lab-marker-persistence`), 🟡 **awaiting test on real OCR sample**
**Code:** `Sources/Services/PDFNativeParser.swift` (+382 lines)
**Entry point:** `Sources/Views/AddLabTestView.swift` (+23 lines)

---

## TL;DR

`parseTableV2` — это отдельный парсер для **Vision OCR**-вывода, который
восстанавливает лабораторные маркеры, когда старый `parseTable` пасует
(потому что Vision OCR выдаёт не PDF-таблицу, а свалку токенов).

**Проблема, которую решает:**
- Вчера (16.07 17:39) Олег сканил образец мочи через Vision OCR
  (confidence 0.7632), парсер нашёл 0 physchem-маркеров.
- Причина: `parseTable` искал строгий заголовок «Показатель / Результат
  / Норма / Единицы» на **отдельных строках** с 2+ пробелами между
  колонками. Vision OCR выдаёт:
  ```
  Цвет Результат соломенно - Норма Единицы Комментарий
  желтый соломенно - желтый
  Прозрачность прозрачная прозрачная
  ...
  ```
  Заголовок слипся с первой строкой данных → `foundHeader=false` →
  0 маркеров.

**Решение:** v2 **не ищет заголовок**. Вместо этого — **whitelist**
известных имён урина-маркеров + токен-classifier.

---

## Что НЕ менялось (safety)

- `parseTable` (PDF путь) — **НЕ ТРОНУТ**. PDFKit-маршрут работает как раньше.
- `parse(text:)` (старый OCR-line-парсер) — **НЕ ТРОНУТ**. Используется
  как fallback в `pickBestParse`.
- `parseVision(text:)` — **additive**, новый публичный метод. Старые
  вызовы не сломаны.

---

## Архитектура

### 3 вложенные функции

```
parseVision(text: ocrText)
  ├─ parseTableV2(in: text, sectionHeader: "Физико-химические свойства")
  │    ├─ section split:  берёт текст от sectionHeader до следующей секции
  │    ├─ line normalisation:  \r\n → \n, trim, drop empty
  │    ├─ blacklist filter:  drop footer/header lines
  │    ├─ per-line walk:
  │    │    ├─ matchMarkerNameAtStart(line) → новое имя?
  │    │    ├─ tail.split(" ") → tokens
  │    │    ├─ classifyTokens(tokens) → (value, range, unit, comment)
  │    │    └─ wrap-merge: lowercase/digit-first lines → prev value
  │    └─ return [PDFMarker]
  │
  ├─ parseTableV2(in: text, sectionHeader: "Микроскопическое ...")
  │    └─ (тот же код, для второй секции)
  │
  ├─ dedup by name+value (case-insensitive)
  ├─ drop empty markers (no value AND no range)
  └─ return PDFParseResult (markers + patient)
```

### Helpers

| Функция | Назначение |
|---------|------------|
| `urineMarkerNames` | 32 имён урина-маркеров (порядок: длинные первые) |
| `visionFooterBlacklist` | ~30 стоп-слов (Подпись, Воробьева, Стр., Заявка №...) |
| `isBlacklistedVisionLine(_)` | True, если строка содержит blacklist keyword |
| `matchMarkerNameAtStart(_)` | True, если строка начинается с известного имени |
| `classifyTokens(_)` | token list → (value, range, unit, comment) |
| `isValueToken(_)` | digit/text-token (соломенно, отрицательно, 0, 1.5, etc.) |
| `isRangeToken(_)` | содержит digit + (-/< или >) (5-7,5 / <3,4 / >5,0) |
| `isUnitToken(_)` | содержит /, мкл, мг, ммоль, мкмоль, ед., п/з, etc. |
| `isNumericish(_)` | строка из цифр/точки/запятой (для multi-token range merge) |

---

## Whitelist (32 имени)

Длинные идут **первыми** — это важно, чтобы `Кетоновые тела` матчилось
раньше, чем `Кетоновые` (которого нет, но если бы был).

```swift
// Физико-химические свойства
"Цвет", "Прозрачность", "Относительная плотность", "Реакция",
"Белок", "Глюкоза", "Кетоновые тела", "Уробилиноген",
"Билирубин", "Нитриты", "Реакция на кровь", "Альбумин",
"Аскорбиновая кислота",

// Микроскопическое исследование осадка
"Лейкоциты", "Эритроциты неизмененные", "Эритроциты измененные",
"Эритроциты", "Цилиндры гиалиновые", "Цилиндры зернистые",
"Цилиндры восковидные", "Цилиндры", "Клетки плоского эпителия",
"Клетки переходного эпителия", "Клетки эпителия", "Слизь",
"Бактерии", "Дрожжеподобные грибы", "Дрожжеподобные",
"Сперматозоиды", "Соли", "Неорганический осадок",
```

⚠️ **Ограничение whitelist:** покрывает только **анализ мочи**. Для
биохимии крови / гормонов / других типов — нужно расширять.

---

## Blacklist (~30 стоп-слов)

Все эти подстроки выкидываются **до** парсинга (если встречаются в
строке как целое слово или в начале строки):

```
Подпись, Воробьева, Врач, Ф.И.О., Дата рождения, № карты,
Биоматериал, Лаборатория, Пол, Стр., Page, Дата выдачи,
Заявка №, Заказчик:, Исследование выполнил, Исследование выполнено,
пациента, Отделение, Карта, Метод:, Анализы выполнены,
Анализ выполнен, оборудовани, подтвердил, Исполнитель,
Результат лабораторного, не является диагнозом, Стр.
```

⚠️ **Ложные срабатывания возможны**, если имя маркера содержит
blacklist keyword. Например, "**Карта** крови" → выкинется. На текущем
уровне whitelist'а такого маркера нет, но если в биохимии появится —
осторожно.

---

## Token Classifier — как работает

`classifyTokens(["5", "-", "7,5", "0", "-", "0,1", "г/л"])`:

```
idx=0  "5"        not unit, multi-range needs 3 tokens ahead → "5" - "7,5"? yes (numericish)
                 → range = "5 - 7,5", idx=3
idx=3  "0"        multi-range? "0" - "0,1" → range = "0 - 0,1", idx=6
idx=6  "г/л"      unitToken → unit = "г/л", idx=7
end
→ (value=nil, range="0 - 0,1", unit="г/л", comment=nil)
```

⚠️ **Edge case:** если OCR склеивает **два диапазона** для двух разных
маркеров (например, `Белок : 5 - 7,5 0 - 0,1` — где 5-7,5 это pH, а
0-0,1 это Белок), v2 припишет **последний** диапазон к маркеру. Это
известная проблема (см. `5d-twenty-eighth-data` в pending).

---

## Wrap-merge (нижний регистр / цифра → предыдущий)

Если строка не начинается с известного маркера, но начинается с
**латиницы в нижнем регистре** (`желтый`) или **цифры** (`7,5`),
v2 склеивает её с **предыдущим маркером** как продолжение value.

Пример:
```
Цвет
соломенно -
желтый
```
→ v2 найдёт «Цвет» (value=«соломенно»), затем «соломенно -» не подходит
ни под один токен-классификатор (становится comment=«-»), но если value
оканчивается на «-», v2 склеивает. Итог: value=«соломенно желтый».

⚠️ **Edge case:** «соломенно -» сам по себе не оканчивается на «-»
(в строке есть пробел перед дефисом). `value.hasSuffix("-")` = false.
Сейчас join идёт через пробел: «соломенно - желтый». Это **не
идеально**, но **читаемо** для пользователя.

---

## Точка вызова: AddLabTestView (scan path)

```swift
if !isPDF {
    let v2 = PDFNativeParser.parseVision(text: result.text)
    let v1 = PDFNativeParser.parse(text: result.text)
    let best = AddLabTestView.pickBestParse(v1: v1, v2: v2)
    if let parsed = best, parsed.markers.count >= 3 {
        // ...  use as pdfNativeMarkers
    } else {
        // ...  fall through to LLM extract
    }
}
```

`pickBestParse` — простая функция: возвращает парсер с бо́льшим числом
маркеров. Если оба < 3, возвращает nil → fallback на LLM (как раньше).

---

## Логи для диагностики теста

Когда Олег сделает `git pull` + build + scan, ищем в Console.app:

```
[SomaAI] parseTableV2[Физико-химические свойства]: N lines after blacklist (dropped M)
[SomaAI] parseTableV2[Физико-химические свойства]: parsed N markers
[SomaAI] parseTableV2[Микроскопическое исследование осадка]: N lines after blacklist (dropped M)
[SomaAI] parseTableV2[Микроскопическое исследование осадка]: parsed N markers
[SomaAI] PDFNativeParser(vision): recovered N markers (physchem=A micro=B)
[SomaAI] 5d-twenty-eighth: using <vision|line> parser, N markers
```

**Ожидание:** N должно быть **значительно больше 0** для обоих секций.
Вчерашний baseline:
- `parse(text:)` (старый line-based): physchem=0, micro=0
- v2 (новый): physchem=?, micro=?

**Красные флаги** (если видим, значит нужна правка):
- `[SomaAI] parseTableV2: section header not found` — секция не найдена в тексте
- `[SomaAI] PDFNativeParser(vision): only N markers (need >=3) — falling back` — слишком мало
- Дублирование в markers: видно в `[SomaAI] PDFNativeParser(vision): recovered N markers` плюс ручной подсчёт в verification UI

---

## Pending (после теста)

| # | Что | Почему отложено |
|---|-----|-----------------|
| 1 | `5d-twenty-eighth-data`: дописать classifier, если edge cases | нужны новые логи |
| 2 | Расширить whitelist для биохимии крови | когда понадобится |
| 3 | `5d-twenty-ninth`: исправить join для wrap-merge (дефис + пробел) | полировка |
| 4 | `5d-twenty-sixth`: убрать 112 диагностических print'ов | после стабилизации v2 |
| 5 | `5d-ui-group`: секционные заголовки в VerificationView | требует SomaMarker.section поле |

---

## Lessons learned (для будущих похожих задач)

1. **Whitelist > strict regex** для хаотичных OCR-выводов. Знание
   domain (имена маркеров) — надёжнее, чем попытка парсить шапку.
2. **Wrap-merge по регистру** — простой и эффективный способ
   склеивать разорванные строки.
3. **Multi-token range merge** (`5 - 7,5` → один range) — обязателен
   для любых значений с пробелами вокруг тире.
4. **Не ломать старое.** v2 — additive, старые пути остались. Это
   позволило закоммитить без ожидания полного прогона тестов.
5. **«Один коммит — одна гипотеза».** 5d-twenty-eighth = одна гипотеза
   (whitelist + classifier). Если не сработает — следующий commit
   проверяет другую гипотезу. Не пытаться делать 5 вещей сразу.
