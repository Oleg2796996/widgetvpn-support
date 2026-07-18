# 2026-06-26 — SomaAI session (12:30 – 17:40 MSK)

## Context
This was a continuation of the SomaAI session started earlier today. Focus: build
and harden the document-extraction pipeline so users can scan medical documents
(discharge summaries, lab results, prescriptions, etc.) and get structured data
even when the LLM endpoint is slow or down.

Branch: `fix/lab-marker-persistence` (NOT merged to main — Oleg decides).

## Sprint log (chronological, every commit was tested by Oleg between commits)

### Sprint 1 (morning) — already in MEMORY.md
- Non-Empty rule in extractor prompts (5c72fe8)
- Hybrid classifier regex precheck (61064d2)
- JSON repair + 25s per-call timeout (59f9388)
- iOS SF Symbol fixes (00d8a57, 94ca666)
- Overall guard 35s → 50s (350a4a1)
- Model switch code/medium → agent/low (70aac59) — REVERTED
- LocalExtractor skeleton, 7 type-specific strategies (f7a15d6)
- Missing `}` fix (3e49b87)
- NSRegularExpression vs StringProtocol fix (39e4438)
- Sections dedup by key (dec8e88) — fixed ForEach ID collisions

### Sprint 4.3 — race condition fix (1806d11)
**Bug**: withTaskGroup(of: SomaExtractionResponse.self) used `group.next()`
which returns whichever task completes first. When the 50s sleep task and the
extract-then-LocalExtractor task both finished at nearly the same time, the
sleep task's 'unknown fallback' result won the race and overrode LocalExtractor's
9 valid sections at conf=0.7.

**First attempt (rejected)**: used sentinel `nil` to mean "timer fired", but
the loop had `break` after sleep(5s) which terminated the await too early.

### Sprint 4.4 — bench.sh tool (0996188)
- Created `scripts/bench.sh` for benchmarking Wormsoft model aliases.
- Reads `WS_KEY` from env (never hardcoded) — protects the API key from leaking.
- 19 models tested in sequence with warmup + per-request HTTP/TIME.

### Sprint 4.5 — overall guard 75s + race-await fix (6b56323)
**Bug**: after the user's VPN went off and Wormsoft came back, the LLM
responded with 11 sections at conf=0.925 — but the overall 50s guard fired
right after and overrode it with 'unknown fallback'.

**Fix**:
1. `for await r in outerGroup` no longer `break`s on `nil` (timer fired).
   It continues iterating waiting for the pipeline's non-nil result.
2. Bumped overall guard from 50s to 75s — clinical-extraction payloads are
   legitimately 30-60s round trips through Wormsoft.
3. Added a drain loop at the end to catch pipeline results that arrive a
   few ms after the timer's iteration.
4. Moved LocalExtractor fallback into processDocument's outer catch
   (previously only in extractDocument) — if smartClassify itself throws
   we still get a local extraction instead of just raw text.

**Result**: 11 sections at conf=0.925 now reach the UI.

### Sprint 4.6 — type override: dischargeSummary vs epicrisis (e4eace6)
**Bug**: Even when smartClassify correctly returned `dischargeSummary@0.9`
(via regex precheck on 'Эпикриз выписной'), the LLM extract step was
returning `type: 'epicrisis'` and overriding it. The user saw documents
saved with the wrong type.

**Root cause**: `SomaPrompts.epicrisisExtractor` let LLM choose among 3 types:
```
"type": "<epicrisis|consultation|dischargeSummary>"
```
LLM picked 'epicrisis' because that word literally appears in the doc title.

**Fix (two layers)**:
1. **Prompt lock**: `epicrisisExtractor(forType: DocumentType)` now embeds
   the EXACT type in the JSON schema as `"type": "<forType.rawValue>"` and
   adds a hard rule per type:
   - dischargeSummary: "выписной эпикриз = discharge summary, NOT epicrisis"
   - epicrisis: "DO NOT set type to dischargeSummary"
   - consultation: "consultation/осмотр/приём"
2. **Validate override**: `validate(extraction:classification:expectedType:)`
   forces the final response.type to match what smartClassify said. Logs
   a warning when override happens so we can see how often LLM misclassifies.

**Both layers needed**:
- The prompt lock prevents most cases (cleaner JSON output).
- The validate override is belt-and-suspenders for cases where LLM ignores
  the prompt instruction.

## Current pipeline state (post e4eace6)

| Step | What | Timeout | Fallback |
|---|---|---|---|
| OCR | VNDocumentCameraViewController + Vision | — | Image preprocessing (binarize) |
| Classify | regex precheck → 1 LLM call (with 3 windows) | 8s | regex patterns |
| Extract | type-specific prompt + JSON schema | 25s | LocalExtractor per-type strategy |
| Validate | dedupe + org prefer + **type override** | — | — |
| Overall guard | processDocument race group | 75s | raw text in 1 section |
| LocalExtractor | per-type regex fallback | <100ms | — |

## Live issues observed in this session

### Wormsoft endpoint instability
- Day 2 of intermittent 25-35s timeouts on `wormsoft/code/medium`.
- User had VPN on initially — endpoint timed out. With VPN off, endpoint
  worked. Conclusion: split-tunnel the VPN (Wormsoft should go direct).
- When LLM times out, LocalExtractor consistently provides 9 sections at
  conf=0.7 for clinical documents, and 4 markers for lab results.
- **Worst case**: user always gets a saved document, never loses data.

### LocalExtractor markers — too few
- `localExtract type=labResult → markers=4, conf=0.7`
- Only 4 markers saved when the lab probably had 15-20.
- LabRowParser in LocalExtractor needs better patterns for this specific
  lab format ("Научно-клинический центр №2 ФГБНУ «РНЦХ им. акад. Б.В.
  Петровского» Клинико-диагностическая лаборатория").
- **Action for next session**: get full OCR text from this lab, add patterns.

### Title "--- Page 1 ---" leak
- `extractTitle()` in LocalExtractor picked up the first non-empty line,
  which is the OCR page header `--- Page N ---` I add in OCRPipeline.
- Need to filter out lines that match `^--- Page \d+ ---$`.

## Sprint backlog (carry-over)

| Sprint | Description | Status |
|---|---|---|
| 4.7 | Multi-model fallback (try 3 models in 5s each) | pending |
| 4.8 | extractTitle() filter for `--- Page N ---` | quick fix |
| 4.9 | LabRowParser improvement for РНЦХ format | needs OCR text |
| 4.10 | Type-picker in VerificationView (user can override type pre-save) | UI polish |
| 4.11 | Multi-page discharge summaries — LabRowParser for embedded labs | — |
| 5.0 | Unit tests for LocalExtractor (date, header, org patterns) | — |
| 5.1 | "Источник: LLM" vs "Источник: Local regex" badge in UI | UX |

## Git state at session close

```
e4eace6 (HEAD -> fix/lab-marker-persistence)
        fix: LLM was overriding dischargeSummary → epicrisis in extract step
6b56323 fix: overall guard 50s → 75s + fix premature break in race-await loop
0996188 tools: add bench.sh for benchmarking Wormsoft model response times
1806d11 fix: overall guard race overrode LocalExtractor result with unknown
dec8e88 fix: dedup LocalExtractor sections by key
4295518 perf: revert model alias to wormsoft/code/medium
70aac59 perf: switch to wormsoft/agent/low  ← REVERTED
5c72fe8 prompt: Non-Empty rule
... (earlier history)
```

## Key file locations (WSL mirror)

```
~/SomaAI_Final/                              # WSL mirror
  Sources/
    Services/
      SomaAPIClient.swift                    # LLM pipeline + classify + extract + validate
      LocalExtractor.swift                   # regex fallback (370 lines)
      OCRPipeline.swift                      # Vision + ImagePreprocessor
      ImagePreprocessor.swift                # CIFilter enhancements
      PDFPage+Render.swift                   # PDF rendering
    Models/
      Soma_AI_Models.swift                   # DocumentType, LabTest, DocumentField, PrescribedMed
    Views/
      MainTabView.swift                      # @Query hoisted here
      LabVaultView.swift
      LabTestDetailView.swift
      AddLabTestView.swift
      DocumentScannerView.swift              # VNDocumentCameraViewController
      VerificationView.swift                 # polymorphic switch on documentType
      BrainView.swift                        # RAG consultant (full-passport fallback)
      ProfileView.swift
  scripts/
    bench.sh                                 # Wormsoft benchmark
  project.yml                                # XcodeGen
```

## Workflow reminder for Oleg

1. `cd ~/SomaAI && git pull` — pull from fix/lab-marker-persistence
2. `xcodegen generate` — pick up new Sources/Services/ + Sources/Views/ files
3. Xcode: `Cmd+Shift+K` (clean) → `Cmd+R` (run)
4. Scan document, copy `[SomaAI]` logs from Console.app, send back to assistant

## ⚠️ Security incident
- User sent their Wormsoft API key (`19b60b...e782`) in chat at #18564.
- This was visible to the assistant. Telegram bots don't have E2E.
- **MUST** revoke this key on Wormsoft LK and create a new one.
- New key should be stored in `~/.zshrc` or 1Password, **never** in chat.
- The bench.sh script uses `WS_KEY` env to avoid future leaks.

## Bottom line

SomaAI is **feature-complete** for the 9 document types with LLM-or-LocalExtractor
extraction. Wormsoft instability is mitigated by the LocalExtractor fallback and
race-aware overall guard. Next session should focus on improving lab marker
recognition with a real OCR sample from the РНЦХ lab format.

User is switching to another project after this memory flush.