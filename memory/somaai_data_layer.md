# SomaAI Data Layer Architecture: Universal Medical Document

## 1. Evaluation of Current Implementation

### Current Approach: `LabTest` as Universal Document
The current implementation uses `LabTest` as a "God Object" for all medical documents, utilizing a `documentType` discriminator.

**Pros:**
- **Backward Compatibility:** Existing users' data remains intact because the class name and core fields (`date`, `provider`, `testName`) are preserved.
- **Simplicity:** Avoids complex SwiftData polymorphic relationships which can be brittle in early iOS 17+ versions.
- **Flexibility:** The addition of `DocumentField` and `PrescribedMed` allows the model to adapt to different document structures without requiring a new schema for every single medical form.

**Cons:**
- **Semantic Dissonance:** The class name `LabTest` is misleading for an "Epicrisis" or "Vaccination Record".
- **Field Pollution:** Fields like `sampleType` and `method` are irrelevant for most documents other than lab results.

**Verdict:** 
The approach is **pragmatic and correct for the current stage**. Switching to a full inheritance hierarchy (`MedicalDocument` $\rightarrow$ `LabResult`, etc.) in SwiftData often leads to migration headaches and performance issues with `@Relationship`. The "discriminator pattern" is safer.

**Recommendations:**
1. **Rename via Typealias:** Internally, the class must stay `LabTest` for storage, but the codebase should use a typealias `MedicalDocument` to improve readability.
2. **Refine Fields:** Move `sampleType` and `method` into `structuredFields` or keep them as optional, documenting that they are `labResult` specific.

---

## 2. Final `DocumentType` Enum

```swift
enum DocumentType: String, Codable, CaseIterable {
    case labResult        // Лабораторный анализ
    case epicrisis        // Эпикриз
    case prescription     // Рецепт / Назначения
    case referral         // Направление
    case consultation     // Консультативное заключение
    case dischargeSummary // Выписной эпикриз
    case imagingReport    // Заключение (Рентген/КТ/МРТ/УЗИ)
    case vaccination      // Вакцинация
    case unknown          // Не определено

    var displayNameRU: String {
        switch self {
        case .labResult: return "Анализ"
        case .epicrisis: return "Эпикриз"
        case .prescription: return "Рецепт"
        case .referral: return "Направление"
        case .consultation: return "Консультация"
        case .dischargeSummary: return "Выписка"
        case .imagingReport: return "Диагностика"
        case .vaccination: return "Вакцинация"
        case .unknown: return "Документ"
        }
    }

    var displayNameEN: String {
        switch self {
        case .labResult: return "Lab Result"
        case .epicrisis: return "Epicrisis"
        case .prescription: return "Prescription"
        case .referral: return "Referral"
        case .consultation: return "Consultation"
        case .dischargeSummary: return "Discharge Summary"
        case .imagingReport: return "Imaging Report"
        case .vaccination: return "Vaccination"
        case .unknown: return "Document"
        }
    }

    var iconName: String {
        switch self {
        case .labResult: return "testtube.2"
        case .epicrisis: return "doc.text"
        case .prescription: return "pills"
        case .referral: return "arrow.right.doc"
        case .consultation: return "stethoscope"
        case .dischargeSummary: return "arrow.uturn.left.doc"
        case .imagingReport: return "rectangle.dashed.badge.record"
        case .vaccination: return "syringe"
        case .unknown: return "doc"
        }
    }
    
    var colorName: String {
        switch self {
        case .labResult: return "blue"
        case .prescription: return "green"
        case .epicrisis, .dischargeSummary: return "purple"
        case .imagingReport: return "orange"
        default: return "gray"
        }
    }
}
```

---

## 3. Marker Abstraction & Medication

To keep the data layer clean, we distinguish between **extracted data** (from a document) and **long-term health state** (medications the user is taking).

- **`LabMarker`**: Stays specific to `LabResult`. It represents a specific measurement.
- **`PrescribedMed`**: Represents a medication *mentioned in a specific document*. It is a "fragment" of the document.
- **`Medication`**: Represents the *current state* of the user's therapy (Global Medication List).

**Relationship:**
When an LLM processes a `Prescription` document, it creates `PrescribedMed` entries. The app can then offer to "Add to My Medications", which transforms a `PrescribedMed` into a global `Medication` object.

---

## 4. BrainContext Design

The `BrainContext` is the projection of the database into a format the LLM can easily digest. It should be agnostic of the internal `@Model` structure.

```swift
/// The structured context sent to the AI Assistant
struct BrainContext: Codable {
    let documentId: UUID
    let documentType: DocumentType
    let documentDate: Date
    let title: String
    let summary: String
    let fragments: [BrainFragment]
    let confidence: Double
}

/// A single piece of extracted information
struct BrainFragment: Codable {
    let key: String
    let value: String
    let unit: String?         // Relevant for LabMarkers
    let referenceRange: String? // Relevant for LabMarkers
    let flag: String?         // High/Low/Critical
    let category: FragmentCategory
}

enum FragmentCategory: String, Codable {
    case marker      // Lab result measurement
    case medication   // Prescribed drug
    case clinicalNote // General finding/diagnosis
    case administrative // Clinic, Doctor, etc.
}
```

---

## 5. Migration Strategy

Since we are using the **Discriminator Pattern** (keeping the class name `LabTest` but adding fields), a heavy `VersionedSchema` migration is not strictly required for the database to load. However, for data integrity, we should implement a `MigrationPlan`.

### Steps:
1. **Schema V1 $\rightarrow$ V2**:
   - Introduce `documentTypeRaw` with a default value of `"labResult"`.
   - Introduce `rawText` as an empty string.
   - Existing records will automatically be treated as `labResult` due to the default value in the `LabTest` class.

### Implementation Detail:
```swift
enum SomaSchemaV1: VersionedSchema {
    static var versionIdentifier = Schema.Version(1, 0, 0)
    static var models: [any PersistentModel.Type] { [LabTest.self, UserProfile.self, ...] }
}

enum SomaSchemaV2: VersionedSchema {
    static var versionIdentifier = Schema.Version(1, 1, 0)
    static var models: [any PersistentModel.Type] { [LabTest.self, DocumentField.self, PrescribedMed.self, ...] }
}

enum SomaMigrationPlan: SchemaMigrationPlan {
    static var stages: [MigrationStage] {
        [
            .lightweight(from: SomaSchemaV1.self, to: SomaSchemaV2.self)
            // SwiftData handles adding optional/defaulted properties automatically.
        ]
    }
    static var compatibleVersion: Schema.Version = .init(1, 0, 0)
}
```

**Crucial Note:** If the app is already in production, adding non-optional properties without defaults will crash the app. Always provide default values (e.g., `var rawText: String = ""`) for new fields in `@Model`.
