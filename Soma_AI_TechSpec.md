# Soma AI — Technical Specification (v1.0)

## 1. Vision & Positioning
**Soma AI** is a personal health data management system for iOS. Its primary purpose is to systematize fragmented medical records into a structured "Health Passport" to facilitate informed communication between a patient and their healthcare provider.

### 1.1 Safety Boundaries (App Store Compliance)
To comply with Apple's guidelines regarding medical advice, Soma AI is positioned as a **Data Organizer**, not a diagnostic tool.
- **Soma AI DOES NOT:** Provide medical diagnoses, prescribe medication, or suggest changes to doctor-prescribed therapy.
- **Soma AI DOES:** Structure lab results, track health trends, and generate "Patient Briefs" to assist users in their discussions with licensed physicians.
- **Mandatory Disclaimer:** Every AI-generated summary or data organization must be accompanied by a clear disclaimer that the information is for organizational purposes and must be verified by a licensed physician.

### 1.2 Language Support Strategy
To ensure medical accuracy and minimize hallucinations, Soma AI follows a tiered language rollout:
- **Phase 1 (Core):** English and Russian. Full support for parsing and data organization.
- **Phase 2 (Expanded):** Major European languages (German, French, Spanish) upon verification of parsing accuracy.
- **Phase 3 (Global):** Other popular languages based on user demand and accuracy benchmarks.

---

## 2. System Architecture (The Three-Subsystem Model)

### SUB-1: Data Collector (Cloud-Enhanced)
**Goal:** Transform raw medical documents (PDFs, photos) into structured data.
- **Flow:** Image $\to$ OCR (Apple Vision) $\to$ LLM Parser (Cloud) $\to$ Normalized JSON.
- **Standardization:** All laboratory values are mapped to **LOINC** (Logical Observation Identifiers International) codes.

### SUB-2: Health Passport (Local Storage)
**Goal:** Secure, persistent, and private storage of medical data on-device.
- **Implementation:** SwiftData / CoreData with encryption.
- **Data Modules:**
    - **Core Profile:** Age, gender, blood type, genetics, chronic conditions, allergies.
    - **Lab Vault:** Historical lab tests, values, reference ranges, and LOINC mappings.
    - **Drug Stack:** Current medications, dosage, schedule, and therapy history.
    - **Event Timeline:** Symptoms, doctor visits, surgeries, and health events.

### SUB-3: AI Consultant (Hybrid Inference)
**Goal:** Provide insights and analysis based on the Health Passport.
- **Local Tier (Llama 3.2 / Gemma 2):**
    - Semantic search over the Health Passport.
    - Rapid "Red Flag" detection (Triage).
    - Basic summarization of local notes.
- **Cloud Tier (GPT-4o / Claude 3.5):**
    - Complex interpretation of lab trends.
    - Drug-Drug Interaction (DDI) checks.
    - Generation of "Patient Briefs" for doctors.
    - Second Opinion analysis.

---

## 3. Technical Stack

| Layer | Technology |
| :--- | :--- |
| **UI Framework** | SwiftUI |
| **Local Database** | SwiftData |
| **Local AI Runtime** | MLX Swift / Core ML (Apple Neural Engine) |
| **Local AI Models** | Llama 3.2 (1B/3B) or Gemma 2 (2B) $\to$ 4-bit Quantized |
| **Cloud AI API** | OpenAI GPT-4o / Anthropic Claude 3.5 |
| **OCR / Vision** | Apple Vision Framework |
| **Security** | FaceID/TouchID + Keychain + End-to-End Encrypted iCloud Backup |

---

## 4. Implementation Roadmap

### Phase 1: The Vault (Foundation)
- Implement SwiftData models for the Health Passport.
- Build the UI for manual data entry and profile management.
- Basic file organization for medical documents.

### Phase 2: The Collector (Automation)
- Integrate Apple Vision for OCR.
- Build the Cloud Parser pipeline (Text $\to$ JSON).
- Implement the LOINC mapping logic.

### Phase 3: The Brain (Intelligence)
- Integrate MLX Swift for local model inference.
- Implement semantic search (Embeddings) over local data.
- Build the Cloud Consultant interface for complex analysis.

### Phase 4: Compliance & Polish
- Add mandatory medical disclaimers.
- Implement "Export to PDF" for Doctor's Briefs.
- Final security audit and App Store submission preparation.
