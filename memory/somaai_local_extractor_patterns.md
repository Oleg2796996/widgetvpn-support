# SomaAI Local Regex Fallback Design

## 1. Core Strategy: `localExtract`
The goal is to replace the failing Wormsoft LLM endpoint with a deterministic Swift-based parser.

### Function Signature
```swift
func localExtract(_ text: String, type: DocumentType) -> SomaExtractionResponse {
    let date = extractBestDate(text)
    let org = extractOrganization(text)
    let title = extractTitle(text, type: type, date: date)
    
    var markers: [SomaMarker]? = nil
    var medications: [SomaMedication]? = nil
    var sections: [SomaSection]? = nil
    var confidence = 0.4 // Baseline for regex fallback

    switch type {
    case .labResult:
        markers = extractLabMarkers(text)
        confidence = markers?.isEmpty == false ? 0.7 : 0.3
    case .epicrisis, .dischargeSummary, .consultation:
        sections = extractClinicalSections(text)
        confidence = sections?.isEmpty == false ? 0.7 : 0.3
    case .prescription:
        medications = extractMedications(text)
        confidence = medications?.isEmpty == false ? 0.7 : 0.3
    case .referral:
        sections = extractReferralSections(text)
        confidence = sections?.isEmpty == false ? 0.7 : 0.3
    case .imagingReport:
        sections = extractImagingSections(text)
        confidence = sections?.isEmpty == false ? 0.7 : 0.3
    case .vaccination:
        sections = extractVaccinationSections(text)
        confidence = sections?.isEmpty == false ? 0.7 : 0.3
    case .unknown:
        sections = splitIntoParagraphs(text)
        confidence = 0.2
    }

    return SomaExtractionResponse(
        type: type.rawValue,
        date: date,
        organization: org,
        title: title,
        confidence: confidence,
        markers: markers,
        medications: medications,
        sections: sections
    )
}
```

---

## 2. Extraction Patterns

### A. Section Header Regex Table (RU + EN)
Used for `epicrisis`, `dischargeSummary`, `consultation`, `referral`, `imagingReport`.
**Pattern**: `^([А-ЯA-Z][а-яa-z ]{2,30}?):\s*` (Line start, Capitalized, ends with colon).

| Category | Russian Patterns | English Patterns |
| :--- | :--- | :--- |
| **General Clinical** | Жалобы, Анамнез, Анамнез заболевания, Объективный статус, Status localis, Диагноз, Основной диагноз, Сопутствующий диагноз, Лечение, Операция, Операции, Рекомендации, Вывод, Особенности течения заболевания, Детали | Complaints, Anamnesis, History of present illness, Objective status, Diagnosis, Primary diagnosis, Comorbidities, Treatment, Surgery, Operation, Operations, Recommendations, Conclusion, Details |
| **Referral** | Куда, Цель, Обследования, Направление | Target, Reason, Required tests, Referral |
| **Imaging** | Модальность, Область, Описание, Заключение | Modality, Body region, Description, Conclusion |
| **Vaccination** | Вакцина, Препарат, Серия, Доза, Реакция | Vaccine, Lot, Dose, Reaction |

### B. Lab Marker Extraction (`labResult`)
**Pattern**: `^(.{2,4})\s+([-+]?\d*\.?\d+)\s+([a-zA-Z\/%µ\s]+)\s+(.*)$`
1. **Name**: First 2-4 chars or until first large whitespace.
2. **Value**: Numeric sequence (including decimals/signs).
3. **Unit**: Latin characters, %, $\mu$, or common units (г/л, ммоль/л).
4. **Range**: Everything remaining on the line.
*Heuristic*: Walk line-by-line. If a line matches `\d+` and has a unit, treat it as a marker.

### C. Medication Extraction (`prescription`)
**Patterns**:
1. **Dose match**: `(.+?)\s+по\s+(\d+\s*(mg|мг|мл|таб|кап))`
2. **Rp match**: `Rp\.\s+([A-Z][a-z\s\-]+)`
3. **Numbered list**: `^\d+[\.\)]\s+(.+)$`
*Logic*: Extract drug name, then look for "по [dose]" or "[\d] раз в день" in the same line or following line.

---

## 3. Administrative Heuristics

### Date Normalization
**Goal**: YYYY-MM-DD. Prefer the **LAST** date found (usually the discharge/sign-off date).
1. `(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})` $\rightarrow$ normalize to ISO.
2. `(\d{1,2})\s+([а-яa-z]+)\s+(\d{4})` $\rightarrow$ Map Russian month (января $\rightarrow$ 01) $\rightarrow$ ISO.
3. `(\d{4})-(\d{2})-(\d{2})` $\rightarrow$ ISO.

### Organization Extraction
**Keywords**: `ГКБ, Больница, Клиника, Медицинский центр, Hospital, Clinic, Medical Center, Диагностический центр`.
**Heuristic**:
1. Scan for keywords.
2. Take the line containing the keyword.
3. If the line is short, take the current line + next 2 lines.
4. Trim markers like "Адрес:", "Тел:".

### Title Extraction
**Heuristic**: 
1. First non-empty line that matches a `DocumentType` keyword (e.g., "Эпикриз выписной", "Рецепт").
2. If found, append the extracted date: `[Title] ([Date])`.
3. Fallback: First line of the document.

---

## 4. Implementation Metrics

### Effort Estimate
- **Swift Lines**: ~300-450 lines.
- **Test Cases**: 20-30 (5 per major document type) using provided OCR samples.
- **Complexity**: Moderate. Mostly `NSRegularExpression` and string slicing.

### Quality Ceiling
- **High Accuracy (80%+)**: 
    - Structured Lab Results (Table-like).
    - Standardized Epicrisis with "Keyword: Value" format.
    - Vaccination cards.
- **Fallback to Raw Text (30-50%)**:
    - Poor OCR (merged lines).
    - Non-standard medical notes (narrative style without headers).
    - Handwritten-style OCR noise.

### Critical Edge Cases
1. **Hybrid Docs**: (e.g., Blood group results inside an Epicrisis). 
    - *Solution*: If `type == .epicrisis`, don't switch to `labResult` mode; instead, create a section "Лабораторные данные" and dump the regex-found markers there.
2. **Multi-page noise**: Page numbers (e.g., "Стр 1 из 3") appearing mid-section.
    - *Solution*: Filter lines that are exclusively digits or "Page X of Y".
3. **OCR Noise**: `|`, `_`, `~` characters.
    - *Solution*: Pre-process text to replace common OCR artifacts with spaces before regex matching.
