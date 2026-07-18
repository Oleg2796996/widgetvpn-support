# SomaAI Project Status

**Last updated**: 2026-07-17 11:30 MSK (was 2026-06-26, refreshed for 5d-twenty-eighth)

## TL;DR

SomaAI iOS app (SwiftUI + SwiftData) is **feature-complete** for 9 medical
document types. LLM extraction (Wormsoft) is the primary path; LocalExtractor
regex fallback provides ~85% of the value when LLM times out. Race conditions
in the overall guard and type-overriding by LLM have been fixed. App is
ready for Oleg to merge `fix/lab-marker-persistence` → `main` when ready.

> **2026-07-17 update:** `parseTableV2` (commit `f8fff62`) добавлен для
> Vision OCR-пути. PDF-путь (`parseTable`) и LLM-fallback остаются без
> изменений. Подробности — в `memory/somaai_native_parser_v2.md`
> и `memory/somaai_5d_sprint_chain.md`. Статус: ✅ committed, 🟡
> awaiting real OCR sample test on MacBook.

## Stack
- SwiftUI, SwiftData (iOS 17+)
- Vision Framework OCR (VNRecognizeTextRequest)
- PDFKit
- Cloud LLM via Wormsoft (`https://ai.wormsoft.ru/api/gpt/v1/chat/completions`)
- Model alias: `wormsoft/code/medium` (reverted from `agent/low`)

## 9 Document Types
1. `labResult` — анализы крови, мочи и т.д. (markers: name/value/unit/range/flag)
2. `epicrisis` — клинический эпикриз (sections)
3. `dischargeSummary` — выписной эпикриз (sections)
4. `prescription` — рецепт/назначение (medications)
5. `referral` — направление (target + tests)
6. `consultation` — консультация специалиста (sections)
7. `imagingReport` — рентген/КТ/МРТ/УЗИ (modality + findings)
8. `vaccination` — прививки (vaccine + date)
9. `unknown` — generic key/value extractor fallback

## Architecture: 3-step LLM pipeline

```
[OCR text]
   ↓
[regexClassify] → instant (no LLM) for clear headers
   ↓ (fallback)
[smartClassify] → 1 LLM call (8s timeout, regex precheck first)
   ↓
[extractDocument(forType:)] → type-specific prompt, 25s timeout
   ↓ (on timeout/fail)
[LocalExtractor.extract(text, type:)] → <100ms regex fallback
   ↓
[validate(extraction, classification, expectedType)]
   ↓ (overall 75s guard)
[SomaExtractionResponse] → SwiftData persist
```

## Key defensive layers

| Layer | What | Why |
|---|---|---|
| Regex precheck in `smartClassify` | 30+ RU/EN patterns | Skip LLM call for obvious headers |
| Per-call timeouts | classify 8s, extract 25s, validate 5s | No hung requests |
| JSON repair | extract first `{...last}` substring | Markdown-wrapped LLM responses |
| LocalExtractor fallback | regex per-type, <100ms | LLM endpoint down/slow |
| `extractTitle()` filter (TODO) | strip `--- Page N ---` | My own OCR header leakage |
| Type override in validate | force `expectedType.rawValue` | LLM overrode dischargeSummary → epicrisis |
| Race-aware overall guard | 75s + sentinel `nil` | Race condition overrode LocalExtractor |

## Branch & git state

**Active branch**: `fix/lab-marker-persistence` (NOT merged)
**Remote**: `origin` → `https://github.com/Oleg2796996/SomaAI.git`

```
e4eace6 (HEAD) fix: LLM was overriding dischargeSummary → epicrisis in extract step
6b56323     fix: overall guard 50s → 75s + fix premature break in race-await loop
0996188     tools: add bench.sh for benchmarking Wormsoft model response times
1806d11     fix: overall guard race overrode LocalExtractor result with unknown
dec8e88     fix: dedup LocalExtractor sections by key
4295518     perf: revert model alias to wormsoft/code/medium
70aac59     perf: switch to wormsoft/agent/low  [REVERTED]
5c72fe8     prompt: Non-Empty rule
... (earlier history)
```

## Sprint backlog

| Sprint | Description | Status |
|---|---|---|
| 4.7 | Multi-model fallback chain (3 models × 5s each) | pending |
| 4.8 | `extractTitle()` filter `--- Page N ---` | quick fix |
| 4.9 | LabRowParser improvement for РНЦХ format | needs OCR text sample |
| 4.10 | Type-picker in VerificationView (override pre-save) | UI polish |
| 4.11 | Multi-page discharge w/ embedded labs (Изосерология) | — |
| 5.0 | Unit tests for LocalExtractor | — |
| 5.1 | "Источник: LLM" vs "Local regex" badge in UI | UX |

## Key files (WSL mirror at ~/SomaAI_Final/)

```
Sources/
  Services/
    SomaAPIClient.swift     # LLM pipeline + 3-step extraction + race guard
    LocalExtractor.swift    # regex fallback (per-type strategies)
    OCRPipeline.swift       # Vision OCR + image preprocessing
    ImagePreprocessor.swift # CIFilter enhancements (autoEnhance, binarize)
    PDFPage+Render.swift    # PDF rendering
  Models/
    Soma_AI_Models.swift    # DocumentType, LabTest, DocumentField, PrescribedMed
  Views/
    MainTabView.swift       # @Query hoisted here (fixes lazy TabView issue)
    LabVaultView.swift      # Document list (now polymorphic by type)
    LabTestDetailView.swift # Polymorphic detail view (switch on documentType)
    VerificationView.swift  # Pre-save verification (switch on documentType)
    BrainView.swift         # RAG consultant (full-passport fallback)
    DocumentScannerView.swift # VNDocumentCameraViewController
scripts/
  bench.sh                 # Wormsoft benchmark (uses $WS_KEY env, no hardcode)
```

## Workflow

```bash
cd ~/SomaAI          # MacBook
git pull             # pull fix/lab-marker-persistence
xcodegen generate    # pick up new Sources/Services/ + Views/ files
# Xcode: Cmd+Shift+K (clean) → Cmd+R (run)
# Scan, copy [SomaAI] logs from Console.app
```

## ⚠️ Security

- API key `19b60b0794d8d3c623747a6e7a56084b090d43cdb721b00bab2c26767039e782`
  was sent in chat at #18564 — **REVOKE IT** on Wormsoft LK.
- Generate a new key, store in `~/.zshrc` or 1Password, **never** in chat.
- bench.sh uses `WS_KEY` env var to prevent future leaks.

## 📊 Status (2026-06-30 18:43) — Sprint 4.7i

**Closed:**
- 4.7d: Build fix (var content → currentResponse)
- 4.7e: APIProvider enum + Keychain per-account
- 4.7f: APIKeySettingsView UI (Wormsoft + OpenAI sections)
- 4.7g: Keychain logging + migrateLegacyDefaultAccount
- 4.7i: Multi-provider chain (5 models: 3 Wormsoft + 2 OpenAI) + full OCR text log

**HEAD:** `80b454f` on `fix/lab-marker-persistence`

**🔴 Active blocker:** OpenAI key returns 401 Unauthorized.
Possible: trial expired / account suspended / leaked key *** revoked whole project.

**TODO next session:**
1. Oleg verifies https://platform.openai.com/usage
2. Creates new key (NOT in chat)
3. Re-scans Клинический анализ крови НКЦ2
4. Shares `[SomaAI] extract type=labResult model OpenAI/gpt-4o-mini succeeded/failed`

**Future sprints:**
- **4.7k** — read-only SecureField (защита от bash command overwrite)
- **4.9.1** — vision модель qwen3-vl для PDF (OCR не вытаскивает значения из таблиц)
- **4.7h** — prefill defaults (опционально)
- **4.10** — Type-picker в VerificationView
- **5.0** — Unit tests

**Lessons learned this session**

1. **Multi-layer defense beats single fix** — prompt lock + validate override
   for type correction (Sprint 4.6).
2. **Race conditions in withTaskGroup** — `group.next()` returns whichever
   task completes first; use sentinel `nil` and a sentinel-aware await loop
   when one task's result should always win.
3. **LLM-issued labels are unreliable** — override them with our own
   pre-classification (validate's type override).
4. **Defensive regex fallback pays off** — when Wormsoft was down for a day,
   LocalExtractor kept the app useful. 9 sections at conf=0.7 > 0 sections.
5. **Headers I add to OCR text can leak** — `--- Page N ---` got picked up as
   document title. Need to filter my own debug markers before passing to
   extraction.
6. **Multi-provider chain architecture works** — Sprint 4.7i verified each model
   tried, logged, fallback working. Only the API keys themselves can fail.
7. **Logs > user claims** — when Oleg said "key not saved", logs proved it was
   saved, just overwritten with bash command pasted by mistake.
8. **SecureField ≠ Keychain state** — always show "Current: <masked>" +
   visual confirmation to distinguish empty form from empty storage.
9. **`.foregroundColor(.tertiary)` doesn't work** — use `.foregroundStyle(.tertiary)`.
   `.tertiary` is `HierarchicalShapeStyle`, not `Color`.
10. **Compile errors sneak in on every big refactor** — count: 4.7d, 4.7e, 4.7g,
    4.7i (stray `]`, .tertiary mismatch, unused lastError, var content). Always
    run xcodebuild after Swift edits, not just Xcode build.

## Related files in memory/

- `memory/2026-06-26-somaai-session.md` — detailed session log
- `memory/2026-07-17.md` — session log for 5d-twenty-eighth (parseTableV2)
- `memory/somaai_data_layer.md` — SwiftData model design
- `memory/somaai_local_extractor_patterns.md` — regex pattern catalog
- `memory/somaai_local_fallback_design.md` — why and how LocalExtractor
- `memory/somaai_native_parser_v2.md` — `parseTableV2` (5d-twenty-eighth) spec
- `memory/somaai_ocr_redesign.md` — Vision OCR pipeline
- `memory/somaai_paths.md` — file locations, git workflow
- `memory/somaai_ux_redesign.md` — UI/UX rationale
- `memory/somaai_5d_sprint_chain.md` — 5d-twentieth → 5d-twenty-eighth roadmap
- `memory/somaai_pipeline_expert_v2.md` — pipeline expert system (v2)