# Soma AI — Collector Flow Specification (v1.0)

## 1. Objective
Transform unstructured medical documents (photos, PDFs) into a high-precision, structured JSON format compatible with `Soma_AI_Models.swift` while ensuring maximum data privacy and medical accuracy.

---

## 2. The Multi-Stage Pipeline

### Stage 1: Local Capture & Extraction (On-Device)
- **Input:** Image (JPEG/PNG/HEIC) or PDF.
- **Action:** Apple Vision Framework $\to$ OCR.
- **Output:** Raw text dump of the entire document.
- **Privacy Guard:** Initial scan for PII (Personally Identifiable Information) using local regex and Named Entity Recognition (NER).

### Stage 2: Local Triage & Anonymization (Soma-Local)
- **Model:** Llama 3.2 / Gemma 2 (On-Device) + Specialized NER.
- **Actions:**
    1. **Document Verification:** Confirm if the text is actually a medical report.
    2. **Language Detection:** Confirm if the language is supported (RU/EN).
    3. **Multi-Layer PII Scrubbing:** 
       - **Layer A (Regex):** Hard-coded patterns for emails, phone numbers, and standard IDs.
       - **Layer B (NER):** Named Entity Recognition to identify names and locations.
       - **Layer C (LLM):** Final semantic scrub by the local model to catch nuanced PII.
- **Output:** Deeply anonymized raw text.

### Stage 3: Cloud Structuring (Soma-Cloud)
- **Model:** GPT-4o / Claude 3.5 (via API).
- **Prompt Strategy:**
    - **System Role:** "Professional Medical Data Parser".
    - **Context Carry-over:** For multi-page PDFs, the system injects a "Page Summary" of previous pages to maintain continuity of tests and headers.
    - **Task:** Extract markers, values, units, and reference ranges.
    - **Mapping:** Map every marker to its unique **LOINC code**.
    - **Confidence Score:** For every extracted value, the AI provides a confidence score (0.0 - 1.0).
- **Output:** Structured JSON following the `LabTest` and `LabMarker` schema.

### Stage 4: Local Validation & User Approval (On-Device)
- **Action:** Compare extracted JSON against the local database to check for duplicates or contradictions.
- **User Review Interface (Traffic Light System):**
    - **Green:** High confidence, matches typical ranges $\to$ "Confirmed".
    - **Yellow:** Medium confidence or OCR ambiguity $\to$ "Please verify".
    - **Red:** Low confidence or extreme outlier $\to$ "Critical review required".
- **Final Action:** User clicks "Confirm & Save" $\to$ Data is written to SwiftData.

---

## 3. Critical Safety Mechanisms

### 3.1 The "Anti-Hallucination" Guard
- **Cross-Verification:** If the cloud model suggests a LOINC code that doesn't match the marker name, the system flags it as `needs_review`.
- **Value Constraints:** Local validation checks if values are within a "physiologically possible" range to catch OCR errors (e.g., a hemoglobin of 1500 instead of 150).

### 3.2 Privacy Protocol (Zero-Knowledge Lean)
- **Data Minimization:** Only the text content of the document is sent to the cloud. No metadata, no user IDs, no device identifiers.
- **Ephemeral Processing:** Cloud requests are processed without training-data persistence (using API settings that forbid data training).

---

## 4. Error Handling

| Scenario | System Response |
| :--- | :--- |
| **Blurry Image** | Local OCR detects low text density $\to$ Prompt user to retake photo. |
| **Unsupported Language** | Local LLM detects language $\to$ "Language not yet supported. Please try English or Russian." |
| **Parsing Failure** | Cloud model cannot find markers $\to$ "We couldn't find data in this document. Please enter values manually." |
| **Critical Value** | `isCritical` flag set $\to$ Trigger immediate local alert: "High-priority value detected. Please discuss this with your doctor." |
