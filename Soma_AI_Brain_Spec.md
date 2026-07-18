# Soma AI — Brain Specification (v1.0)

## 1. Objective
Implement a high-reasoning medical consulting layer that leverages the structured Health Passport (SUB-2) to provide insights, trend analysis, and preparation for clinical visits, while maintaining strict data privacy through a Hybrid RAG (Retrieval-Augmented Generation) approach.

---

## 2. The Hybrid RAG Architecture

To prevent sending the entire medical history to the cloud, Soma AI uses a "Local Filter $\to$ Cloud Brain" pipeline.

### 2.1 Local Intelligence Layer (The Librarian)
**Runtime:** Local LLM (Llama 3.2 / Gemma 2) + Vector Database.
- **Indexing:** Converts Health Passport entries (Lab results, medications, events) into vector embeddings stored on-device.
- **Retrieval:** When a user asks a question, the Librarian performs a semantic search to find the most relevant data fragments.
- **Category Whitelisting:** To prevent "semantic leakage", the Librarian filters retrieved fragments based on the query category. (e.g., a query about "blood sugar" only retrieves data from `Lab Vault` and `Medications`, blocking `Mental Health` or `Surgical History`).
- **Context Assembly:** Gathers only the necessary, category-approved snippets.

### 2.2 Cloud Intelligence Layer (The Analyst)
**Runtime:** High-reasoning LLM (GPT-4o / Claude 3.5).
- **Input:** A "Context Packet" containing:
    - User's basic anonymized profile (Age, Gender).
    - Relevant data fragments retrieved by the Librarian.
    - The user's specific question.
- **Processing:** Performs complex clinical reasoning, identifies trends, and checks for drug interactions.
- **Grounded Generation Protocol:** The AI is strictly forbidden from guessing causes or providing diagnoses. If data is insufficient, it MUST explicitly state: "Based on the provided data, there is insufficient information to determine a cause; please discuss this with your physician."
- **Output:** A structured response with a mandatory disclaimer and explicit citations of the source data.

---

## 3. Interaction Levels (Complexity Tiering)

### Tier 1: Direct Local Access (Privacy First)
- **Scope:** Simple factual queries.
- **Example:** "What was my last glucose reading?" or "Do I have a penicillin allergy?"
- **Flow:** User $\to$ Local LLM $\to$ SwiftData $\to$ User.
- **Cloud Involvement:** None.

### Tier 2: Trend & Pattern Analysis (Hybrid)
- **Scope:** Longitudinal data analysis.
- **Example:** "How has my cholesterol changed over the last year?"
- **Flow:** User $\to$ Local RAG (collects all cholesterol markers) $\to$ Cloud LLM (analyzes trend) $\to$ User.

### Tier 3: Deep Clinical Reasoning (Cloud-Heavy)
- **Scope:** Complex synthesis and safety checks.
- **Example:** "Analyze the interaction between my new medication and current prescriptions" or "Prepare a brief for my cardiologist."
- **Flow:** User $\to$ Local RAG (collects drug stack + cardiovascular markers) $\to$ Cloud LLM (clinical reasoning) $\to$ User.

---

## 4. Safety & Compliance Guardrails

### 4.1 The "Non-Diagnostic" Response Framework
To avoid App Store rejection, the Cloud LLM must follow a strict output template:
1. **Observation:** "Based on your records, the marker X has increased from A to B."
2. **Citations:** Every observation must link to the local source (e.g., "See: Lab Report from 2024-05-12").
3. **Contextual Meaning:** "In general medical literature, this can be associated with [Y]."
4. **Actionable Question:** "You may want to ask your doctor: 'Could this increase be related to [Z]?'"
5. **Hard Disclaimer:** "This is a data summary, not a diagnosis. Please consult a licensed physician."

### 4.2 Data Minimization Protocol
- **Zero-Persistence:** All cloud requests must be set to "no-train" (ephemeral).
- **Strict Fragmenting:** The Librarian is forbidden from sending the entire Health Passport. It must only send fragments that exceed a specific semantic relevance threshold.

---

## 5. Implementation Roadmap (Phase 3)

1. **Soma-Embedder:** Implement local vectorization of SwiftData objects.
2. **Context-Assembler:** Build the logic to launder and bundle fragments into a Cloud Packet.
3. **Prompt-Engineering:** Create a library of system prompts for the different Tiers (Trend, Interaction, Brief).
4. **UI/UX Implementation:** a chat interface that visually indicates whether a response is "Local" or "Cloud-Powered".

---

## 6. Related Documentation (updated 2026-07-17)

- `memory/somaai_native_parser_v2.md` — **parseTableV2** (5d-twenty-eighth),
  Vision OCR-парсер, который питает `SomaMarker` данными (Librarian inputs).
- `memory/somaai_5d_sprint_chain.md` — roadmap 5d-twentieth → 5d-twenty-eighth.
- `memory/somaai_local_extractor_patterns.md` — regex patterns LocalExtractor (fallback для Brain).
- `memory/somaai_local_fallback_design.md` — why LocalExtractor exists.
- `memory/somaai_data_layer.md` — SwiftData model design.
- `memory/somaai_ocr_redesign.md` — Vision OCR pipeline.
- `memory/SomaAI_status.md` — общий статус проекта (обновлён 2026-07-17).
