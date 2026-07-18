# Design: Local Regex-Based Extraction Fallback for SomaAI

## Overview
To address the critical timeouts of the Wormsoft LLM endpoint, SomaAI requires a deterministic local fallback. This fallback ensures that users can always extract a baseline of structured data from medical documents even when the AI is unavailable, moving from "Raw Text" (0% structure) to "Regex-Structured" (~60-80% accuracy for common formats).

## 1. Architecture & Integration

### Hook Point
The fallback should be inserted in `SomaAPIClient.extractDocument(_:type:)`. 

**Current Flow:**
1. LLM request $\to$ `TaskGroup` with 25s timeout.
2. Catch block $\to$ Returns `SomaExtractionResponse` with `sections: [SomaSection(key: "Сырой текст", value: text, order: 0)]`.

**Recommended Flow:**
1. LLM request $\to$ `TaskGroup` with 25s timeout.
2. Catch block / Decode fail $\to$ **Call `extractDocumentLocal(text, type)`**.
3. `extractDocumentLocal` returns a structured response based on the `DocumentType`.
4. If `extractDocumentLocal` also fails or returns empty, return the existing "Сырой текст" fallback.

**Reasoning:** 
We do NOT race it with the LLM. The LLM is far superior for complex medical language. We only use the local extractor when the LLM is unreachable or fails to produce valid JSON, preserving the "AI-first" quality while eliminating the "broken" state.

---

## 2. Section Header Patterns
The extractor will use a "greedy window" approach: it finds a header, then consumes all text until the next recognized header.

### Clinical Sections (Epicrisis, DischargeSummary, Consultation)
`appliesTo: [.epicrisis, .dischargeSummary, .consultation]`
Patterns (Swift array of tuples):
```swift
let clinicalPatterns: [(regex: String, key: String)] = [
    ("(?:Жалобы|Complaints)[:\\s-]+", "Жалобы"),
    ("(?:Анамнез(?: болезни|заболевания)?|History(?: of present illness)? bazaar)[:\\s-]+", "Анамнез"),
    ("(?:Диагноз(?: клинический|заключительный)?|Diagnosis)[:\\s-]+", "Диагноз"),
    ("(?:Status localis|Объективный статус)[:\\s-]+", "Status localis"),
    ("(?:Особенности течения заболевания|Course of disease)[:\\s-]+", "Детали"),
    ("(?:Операции|Surgery|Operation)[:\\s-]+", "Операции"),
    ("(?:Лечение|Treatment)[:\\s-]+", "Лечение"),
    ("(?:Рекомендации|Recommendations)[:\\s-]+", "Рекомендации"),
    ("(?:Вывод|Conclusion)[:\\s-]+", "Вывод")
]
```

### Other Type-Specific Headers
- **Referral:** `(?:Куда|Target)[:\s-]+` $\to$ "Куда", `(?:Цель|Reason)[:\s-]+` $\to$ "Цель".
- **Imaging:** `(?:Описание|Description)[:\s-]+` $\to$ "Описание", `(?:Заключение|Conclusion)[:\s-]+` $\to$ "Заключение".
- **Vaccination:** `(?:Вакцина|Vaccine)[:\s-]+` $\to$ "Вакцина", `(?:Серия|Lot)[:\s-]+` $\to$ "Серия".

---

## 3. Section Boundary Detection
**Logic:** 
1. Identify all matches of the header patterns in the text.
2. Each match defines the start of a section.
3. The section ends at:
   - The start of the next matched header.
   - A line that looks like a new header (Capital letter starting line + ends with `:`), even if not in our specific dictionary.
   - The end of the document.
4. Trim trailing whitespace and empty lines.

---

## 4. Date, Title, and Org Extraction

### Date Extraction
**Pattern:** `\b(\d{1,2})[\./\s](?:\d{1,2}|[а-яА-ЯёЁ]{3,10})[\./\s](\d{2,4})\b`
- **Normalization:** 
  - If format is `DD.MM.YYYY` $\to$ `YYYY-MM-DD`.
  - If month is name (Russian/English) $\to$ Map to digit.
  - Default to today if no date found.

### Title Extraction
- **Strategy:** Take the first non-empty line of the document.
- **Refinement:** If the line contains "Эпикриз", "Выписка", or "Протокол", combine it with the first found date.
- **Example:** "Эпикриз выписной" + "21.11.2025" $\to$ "Эпикриз выписной (21.11.2025)".

### Organization Extraction
**Patterns:**
1. `(?:Г[КБ]\s?№\s?\d+|ООО\s?['\"].+?['\"]|Медицинский центр.+?)(?=\n|$)`
2. `(?:Национальный.+?центр.+?)(?=\n|$)`
3. Any line containing "Клиника", "Больница", "Hospital", "Clinic" appearing in the first 5 lines.

---

## 5. Local Lab Marker Extractor
For `labResult`, we use a row-based parser rather than section-based.

**Pseudocode:**
```swift
func parseLabRow(_ line: String) -> SomaMarker? {
    // Regex to split by multiple spaces (2+) or tabs
    let tokens = line.components(separatedBy: .whitespacesAndNewlines)
                  .filter { !$0.isEmpty }
    
    guard tokens.count >= 2 else { return nil }
    
    // Token 0: Name (usually first word or phrase)
    let name = tokens[0]
    
    // Find the first token that looks like a number (value)
    guard let valueIdx = tokens.firstIndex(where: { $0.range(of: #"^\d"#, options: .regularExpression) != nil }) else {
        return nil 
    }
    
    let value = tokens[valueIdx]
    let unit = (valueIdx + 1 < tokens.count) ? tokens[valueIdx + 1] : nil
    let range = (tokens.count > valueIdx + 2) ? tokens.last : nil // Usually last token
    
    return SomaMarker(name: name, value: value, unit: unit, referenceRange: range, flag: nil)
}
```

---

## 6. Confidence & Metadata
- **Confidence:** Fixed at `0.4`. 
- **Signal:** This triggers the "LLM not confident" warning in `VerificationView`, signaling to the user that they MUST verify the data manually.
- **Fallback Chain:** `LLM` $\to$ `Local Regex` $\to$ `SomaSection(key: "Сырой текст")`.

## 7. Effort Estimate
| Task | Duration | Complexity |
| :--- | :--- | :--- |
| Implement `extractDocumentLocal` skeleton & hooks | 2 hours | Low |
| Implement Clinical/Referral/Imaging Regex logic | 4 hours | Medium |
| Implement Date/Title/Org Normalization | 3 hours | Medium |
| Implement Tabular Lab Marker parser | 4 hours | Medium |
| Testing with provided epicrisis samples | 4 hours | Low |
| **Total** | **~1.8 Days** | |

## 8. Trade-offs
- **Degraded:** No semantic understanding. If a doctor writes "Patient complained of X" without a "Жалобы:" header, the local extractor will just dump it into the previous section.
- **Works:** Basic structure preservation. The user can still see a list of sections rather than one giant wall of text, and lab values are partially tabularized.
- **Breaks:** Very non-standard formats or handwritten-style OCR (where headers are misread) will fall back to raw text.
