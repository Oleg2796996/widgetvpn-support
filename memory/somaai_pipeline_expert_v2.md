# SomaAI Pipeline Analysis: Root Cause & Recommendations

## 1. Root Cause Analysis
**Most Likely Root Cause: (A) LLM Extractor returned empty `sections: []` due to "Lab-Trap" prompt conflict.**

The document in question starts with high-density lab data (Изосерология), then transitions to a full clinical narrative (Эпикриз). 
- **The Classifier worked**: The `smartClassify` tail-weighted logic correctly identified it as `dischargeSummary` because "Эпикриз выписной" appeared at the end.
- **The Extractor failed**: The `epicrisisExtractor` prompt instructs the model to extract clinical sections. However, the document *starts* with a large block of lab data. GPT-4 class models often suffer from "recency bias" or "priming" where the first few hundred tokens of a large prompt strongly influence the output format. 
- **Specific Failure**: The model likely saw the lab data at the start and shifted into "lab marker mode" (which the `epicrisisExtractor` does NOT have a schema for), resulting in it failing to find the specific "clinical keys" it was told to look for, or simply returning an empty array because it was confused by the hybrid nature of the document.
- **Why not others?**
    - (B) is wrong; classifier worked.
    - (C) is unlikely; `SomaExtractionResponse` is a simple struct.
    - (D) is a possible contributor, but the low confidence (47%) and empty sections without a "raw text" fallback (which occurs on decode fail) suggests a *successful* JSON response that just happened to be empty.
    - (E) Temperature 0 is generally stable.

---

## 2. Actionable Recommendations (Ordered by ROI)

### High Priority: "The Quick Wins"

**1. Implement JSON-Repair / Regex Extract [30min]**
Current logic: `JSONDecoder().decode(SomaExtractionResponse.self, from: data)`.
If the LLM adds a preamble ("Here is the JSON: ..."), the decoder fails and we hit the 0.3 confidence raw-text fallback.
- **Rec**: Use a regex to extract the first `{` and last `}` before passing to the decoder. This prevents total extraction failure when the model is chatty.

**2. Add "Force-Non-Empty" logic to Extractor Prompts [30min]**
The model currently thinks `sections: []` is a valid answer if it's confused.
- **Rec**: Update `epicrisisExtractor`, `referralExtractor`, and `imagingExtractor` to include: *"If you cannot find the specific sections requested but the document contains clinical text, extract the text into a general section called 'Clinical Notes' or 'Details'. NEVER return an empty sections array if the input text is substantial."*

**3. Replace Multi-Vote Classifier with a Hybrid Model [2h]**
3 LLM calls for classification is expensive, slow, and adds 3 points of failure.
- **Rec**: 
    - **Step 1**: Deterministic regex check. If text contains `"Эпикриз выписной"`, `"Выписка из истории болезни"`, or `"Направление на..."` $\rightarrow$ Force Type.
    - **Step 2**: If regex fails, 1 LLM call with the full text (if $< 4k$ tokens) or just Head + Tail concatenated.
    - **ROI**: Massive reduction in latency and cost; increased reliability for standard Russian medical headers.

---

### Medium Priority: Reliability & Testing

**4. Implement an Idempotent Test Suite (Golden Set) [1day]**
Currently, the pipeline is a "black box" dependent on live LLM calls.
- **Rec**: Create a `PipelineTests` target. Save 10 "Golden Samples" (OCR Text $\rightarrow$ Expected Type $\rightarrow$ Expected Keys). 
- Run this as a regression suite. If a prompt change fixes the "Epicrisis" bug but breaks "Lab Results", you'll know immediately.

**5. Log Raw LLM Responses to Disk [30min]**
Currently, we only print `preview` (first 800 chars) to the console.
- **Rec**: Log the *entire* raw JSON response from the `extract` call to a local debug file when `sections.isEmpty` occurs. This is the only way to distinguish between "LLM returned empty" and "Decoder failed".

---

## 3. Summary Table

| Recommendation | Effort | ROI | Impact |
| :--- | :--- | :--- | :--- |
| **JSON-Repair Regex** | 30min | High | Prevents 0.3 fallback on chatty LLM |
| **"Non-Empty" Prompt Rule** | 30min | High | Fixes the observed "Empty Sections" bug |
| **Hybrid Classifier** | 2h | High | $\downarrow$ Latency, $\uparrow$ Determinism |
| **Golden Set Testing** | 1day | Medium | Long-term stability/Regression prevention |
| **Full Response Logging** | 30min | Medium | Critical for debugging edge cases |
