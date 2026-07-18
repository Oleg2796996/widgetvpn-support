# UX Redesign: Universal Medical Documents in SomaAI

This document outlines the transition from a lab-test-specific app to a universal medical document manager.

## 1. Architecture & Naming

### SwiftData Migration (LabTest → MedicalDocument)
To avoid breaking existing user data, we will use a **bridge approach** rather than a hard class rename in the database schema immediately.

- **Current state:** `LabTest` model contains fields like `testName` and `provider`.
- **Recommendation:** 
    - Keep the class name as `LabTest` in the `@Model` definition for now to avoid complex `VersionedSchema` migrations for early users.
    - Use a **typealias** or a **Protocol** to abstract it in the UI: `typealias MedicalDocument = LabTest`.
    - **Schema expansion:** The model already includes `documentTypeRaw`, `organization`, and `rawText`. This allows the system to treat a `LabTest` object as a "Medical Document" based on its `documentType` property.

### UI Naming Variants
| Option | Name | Rationale |
| :--- | :--- | :--- |
| **Option 1 (Modern/Clinical)** | **Health Passport** | Positions the app as a comprehensive identity of health. High perceived value. |
| **Option 2 (Functional/Clear)** | **Medical Records** | Zero ambiguity. Users know exactly what's inside. Standard for healthcare apps. |
| **Option 3 (Personal/Soft)** | **My Health Card** | Feels more intimate and personal. Less "clinical," more "companion." |

**Recommendation:** **"Medical Records"** (or **"Мед. карта"** in RU) for the main tab. It is the most intuitive term for a collection of mixed documents.

### The "Brain"
- **Current:** "Brain"
- **Recommendation:** Rename to **"AI Assistant"** (or **"AI Консультант"**).
- **Why:** "Brain" is a strong brand metaphor, but "AI Assistant" clarifies the *function*. If the brand identity relies on the "Brain" metaphor, keep it, but add a subtitle: *"Your Health Intelligence"*.

---

## 2. AddDocumentView (The Entry Point)

### Field Strategy
The goal is to minimize user friction while ensuring data quality.

**Automatically Determined (AI-extracted):**
- **Document Type:** (e.g., Lab Result, Epicrisis) — *High priority.*
- **Patient Name:** (Verified against UserProfile).
- **Date of Issue:** (Extracted from the header).
- **Organization:** (Hospital/Clinic name).

**User-Input Fields:**
- **Document Title:** (e.g., "Annual Checkup 2024") — *Allows the user to give the doc a nickname.*
- **Category/Type:** (Dropdown, pre-filled by AI) — *Allows manual override if AI misclassifies.*
- **Date:** (DatePicker, pre-filled by AI).
- **Organization:** (TextField, pre-filled by AI).
- **Private Note:** (Optional text field for "Why I did this test").

### "Unknown" Document Handling
If the AI cannot classify the document:
- Show a warning: *"We couldn't automatically categorize this document."*
- Provide a **"Save as General Document"** button.
- The `documentType` defaults to `.unknown`.
- The system still saves the `rawText` and the original image, allowing the user to manually enter details or the AI to re-parse it in a future update.

---

## 3. VerificationView (Universal Verification)

Since different documents have different structures, the `VerificationView` must be **polymorphic**.

### View Structure: `VerificationContainer`
Use a `Group` or a `switch` statement based on `document.documentType`.

- **`case .labResult`**: 
    - **UI:** A Table/List of markers.
    - **Columns:** Name, Value, Unit, Ref Range, Flag.
- **`case .epicrisis`, `.consultation`, `.dischargeSummary`**: 
    - **UI:** A series of `Section` views.
    - **Sections:** Complaints $\rightarrow$ Anamnesis $\rightarrow$ Diagnosis $\rightarrow$ Recommendations.
    - **Editing:** Each section is a `TextEditor` or a list of `DocumentField` (Key-Value pairs).
- **`case .prescription`**: 
    - **UI:** A list of Medication Cards.
    - **Fields:** Drug Name, Dosage, Frequency, Duration.
- **`case .referral`**: 
    - **UI:** Focused cards for "Target Specialist," "Required Tests," and "Reason."

**Implementation Tip:** Use a `List` with different `Row` types. For structured fields, use a `TextField` for the value and a static `Text` for the key.

---

## 4. MedicalDocumentDetailView

### Display Strategy
Use a **Hybrid View**: A consistent header with a dynamic body.

- **Header (Universal):**
    - Title, Date, Organization, Document Type Icon.
    - Action buttons: [Export PDF] [Share with Doctor] [Edit].
- **Body (Type-Specific):**
    - **Lab Results:** Interactive charts for markers that have history.
    - **Epicrisis:** Clean, readable text sections with "AI Summary" at the top.
    - **Prescriptions:** Checklist of meds with "Remind Me" integration.
- **Source Attachment:**
    - Always provide a "View Original" button (opens the photo/PDF in a full-screen viewer). This is critical for medical trust.

---

## 5. BrainView (AI Assistant)

The AI now has a multi-dimensional context. The prompts and suggested questions should reflect this.

### New Query Capabilities
- **Cross-Document Analysis:** *"Compare my cholesterol from the May lab test and the November one."*
- **Prescription Tracking:** *"What medications were I taking during my hospital stay in 2023?"*
- **Synthesis:** *"Based on my epicrisis and last blood test, what should I ask my cardiologist?"*

### Suggested Questions (Empty State)
1. 🧪 *"Analyze the trends in my latest blood tests."*
2. 💊 *"Summarize my current prescriptions."*
3. 📄 *"What were the main conclusions of my last hospital discharge?"*
4. 📅 *"When is my next recommended check-up based on my documents?"*

---

## 6. Iconography (SF Symbols)

| Type | Emoji | SF Symbol | Color Hint |
| :--- | :--- | :--- | :--- |
| Lab Result | 🧪 | `testtube.2` | Blue |
| Epicrisis | 📄 | `doc.text` | Gray |
| Prescription | 💊 | `pills` | Green |
| Referral | ↗️ | `arrow.right.doc` | Purple |
| Consultation | 🩺 | `stethoscope` | Indigo |
| Discharge | 🏥 | `arrow.uturn.left.doc` | Orange |
| Imaging | 🩻 | `rectangle.dashed.badge.record` | Teal |
| Vaccination | 💉 | `syringe` | Red |
| Unknown | ❓ | `doc` | Light Gray |

---

## SwiftUI Implementation Sketch

```swift
struct DocumentContentView: View {
    let document: LabTest // (MedicalDocument)
    
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                headerSection
                
                switch document.documentType {
                case .labResult:
                    LabResultsView(markers: document.markers)
                case .prescription:
                    PrescriptionView(meds: document.prescriptions)
                case .epicrisis, .consultation:
                    StructuredFieldsView(fields: document.structuredFields)
                default:
                    GeneralContentView(text: document.rawText)
                }
                
                originalSourceLink
            }
            .padding()
        }
    }
    
    var headerSection: some View {
        HStack {
            Image(systemName: document.documentType.iconName)
                .foregroundColor(.accentColor)
            Text(document.testName)
                .font(.title2).bold()
        }
    }
    
    var originalSourceLink: some View {
        Button("View Original Document") {
            // Open PDF/Image viewer
        }
        .buttonStyle(.bordered)
    }
}
```
