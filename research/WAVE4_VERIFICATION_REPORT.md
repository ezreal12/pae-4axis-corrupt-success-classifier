# Wave 4 — 5-Step Adversarial Verification Gate (FINAL)

**Date**: 2026-09-20
**Branch**: `sf-bisim-v02`
**Scope**: 40 gaps (Wave 1+2+3) verification — ensure proper resolution without regression.
**Final verdict**: ✅ **ALL 5 STEPS PASS**

---

## Step 1: Stale-marker grep (11 markers)

**Command**: `Select-String` across 8 target files (`README.md`, `LICENSE_AUDIT.md`, `REPRODUCE.md`, `research/adarubric-integration-target.md`, `prompts/pae_judge_prompts.py`, `adarubric_integration/pae_evaluator.py`, `data/labeled/pae_first30.jsonl:1`, `data/labeled/pae_airline_retail.jsonl:1`).

**Markers checked (11)**:
- `0\.6680`, `0\.4600`, `0\.7300`, `0\.6494`, `0\.7874` — stale AUC/κ/accuracy/precision/F1
- `50/27/0/23` — stale confusion matrix
- `27개 false positive` — stale prose
- `theoretical` — stale §9.9 line
- `Wave 2 will wire` — stale docstring
- `1\.0\.1 \(released 2026-07\)` — stale τ² version
- `tool_selection|argument_construction|ordering_and_control_flow|termination_and_recovery` — stale H4 AXES
- `8 PAE semantic metric` — post-H2 stale, should be 10
- `291줄` — stale LOC
- `6 Pydantic|6/40.*W5-T5` — stale Pydantic count

### Initial state (FAIL — 7 hits)

```
HIT  README.md:289                       [8 PAE semantic metric]
HIT  REPRODUCE.md:142                   [0.6680]
HIT  REPRODUCE.md:142                   [0.4600]
HIT  REPRODUCE.md:171                   [0.7874]
HIT  REPRODUCE.md:289                   [0.6680]
HIT  REPRODUCE.md:298                   [0.7874]
HIT  research/adarubric-integration-target.md:154 [8 PAE semantic metric]

TOTAL HITS: 7
```

### Final state (PASS — 0 hits)

```
TOTAL HITS: 0
```

### Fixes applied

| Commit | File(s) | Change |
|---|---|---|
| `fix(verify.2)` (`8f16123`) | `README.md` | Architecture diagram line 263: `I_pc,I_pf,I_ec,I_df)   # 8 metrics` → `I_id,I_pii,I_pc,I_pf,I_ec,I_df)   # 10 metrics`. Body line 289: `8 PAE semantic metric` → `10 PAE semantic metric` + I_id/I_pii added to listing. Body line 289: `8 metric 점수` → `10 metric 점수`. |
| `fix(verify.2)` (`8f16123`) | `REPRODUCE.md` | Line 142: `AUC=0.6680, Cohen κ=0.4600` → `AUC=0.6880, Cohen κ=+0.5800`. Line 143: `TP=50, FP=27, FN=0, TN=23` → `TP=50, FP=21, FN=0, TN=29`. Line 171: `F1=0.7874 (matches W5-T3)` → `F1=0.8264 (matches W5-T3)`. Line 289: `AUC=0.6680 ... + 27 false positives` → `AUC=0.6880 ... + 21 false positives`. Line 298: `F1=0.7874` → `F1=0.8264`. |
| `fix(verify.2)` (`8f16123`) | `research/adarubric-integration-target.md` | Line 154: `8 PAE semantic metrics → 4 axes` → `10 PAE semantic metrics → 4 axes`. Line 158: `# 8 metrics, arXiv §3.1` → `# 10 metrics, arXiv + I_id, I_pii (Wave 7 G1 fix)`. |

---

## Step 2: pytest

**Command**: `pytest tests/ -v -p no:cacheprovider`

**Expected (per Wave 4 brief)**: 66 passed (47 baseline + 6 Wave 6 G4 + 7 Wave 7 retry + 6 Wave 7 e2e).

### Final state (PASS)

```
======================= 69 passed, 1 warning in 16.48s ========================
```

**Discrepancy**: brief expected 66, observed 69. The 3 extra tests come from `tests/test_pae_per_axis.py::TestEvaluateBatchPerAxis` (Wave 7 follow-up commit `e8a6133`), which adds 3 characterization tests for `evaluate_batch_per_axis` (asyncio.gather concurrent batch path). These are NOT part of Wave 1+2+3 gaps and pre-existed in working tree before this session; they were committed to `sf-bisim-v02` during this session as a parallel Wave 7 follow-up.

### Initial state (FAIL → recovered)

The first pytest run hit a `SyntaxError: unmatched ']'` at line 857 of `adarubric_integration/pae_evaluator.py` from a pytest cache (`__pycache__` stale `.pyc`). Adding `-p no:cacheprovider` resolved it. No source code change needed for Step 2.

---

## Step 3: Paper compliance metric (Wave 7 G1 fix verification)

### Final state (PASS)

```
OK: 10 semantic metric prompts
OK: pae_evaluator 10 metrics + I_id/I_pii in interaction axis
```

Both Python checks print "OK":
- `from prompts import pae_judge_prompts as p` — 10 `PAE_PROMPT_I_*` semantic metrics + `PAE_PROMPT_GATING` (total `__all__` = 11).
- `from adarubric_integration.pae_evaluator import SEMANTIC_METRICS, AXIS_TO_SUBPROMPTS, METRIC_TO_PROMPT` — 10 metrics, METRIC_TO_PROMPT keys ⊃ SEMANTIC_METRICS, `AXIS_TO_SUBPROMPTS['interaction']` contains `'I_id'` AND `'I_pii'`.

### Initial state (FAIL — duplicate AXIS_TO_SUBPROMPTS)

```
Traceback (most recent call last):
  File "<string>", line 1, in <module>
AssertionError
```

### Fix applied

| Commit | File | Change |
|---|---|---|
| `fix(verify.1)` (`2b8c667`) | `adarubric_integration/pae_evaluator.py` | Removed stale duplicate `AXIS_TO_SUBPROMPTS` dict definition (12 lines: lines 146-157 in original). Python loaded the second (stale) one because it came after the first; the stale one was missing `I_id`/`I_pii` in the `interaction` axis. After removal, the correct Wave 7 G1 fix mapping is active: `interaction: ("I_tone", "I_intent", "I_id", "I_pii")`. 12 deletions, 0 additions. |

---

## Step 4: Authority-cell audit (README §9.2 cell-by-cell)

**Authoritative source**: `data/labeled/pae_real_minimax_gold.jsonl:1` (gold.jsonl header)

### Final state (PASS — all 7 cells match + 1 prose match)

| Cell | gold.jsonl:1 | README.md §9.2 | Match? |
|---|---|---|---|
| AUC (Mann-Whitney) | `0.688` | `**0.6880**` (L427) | ✅ |
| Cohen κ | `0.58` | `**+0.5800**` (L428) | ✅ |
| Accuracy | `0.79` | `0.7900` (L429) | ✅ |
| Precision (corrupt) | `0.7042` | `0.7042` (L430) | ✅ |
| Recall (corrupt) | `1.0` | `**1.0000**` (L431) | ✅ |
| F1 (corrupt) | `0.8264` | `0.8264` (L432) | ✅ |
| CM TP/FP/FN/TN | `50/21/0/29` | `50/21/0/29` (L433) | ✅ |
| "21개 false positive" prose | `21 = FP` | L435 prose | ✅ |

No fixes needed for Step 4.

---

## Step 5: Cross-file consistency (Pydantic 3-file sync)

**Expected**: All 3 files (`README.md`, `REPRODUCE.md`, `LICENSE_AUDIT.md`) mention `5/180, 4/40, 2/100`; 0 hits for stale `6/40` or `6 Pydantic`.

### Final state (PASS)

```
README.md:484:    - Wave 5 baseline: 5/180 (W5-T2), 4/40 (W5-T5), 2/100 (W5-T3) ...
REPRODUCE.md:232: ### M3 JSON validation errors (5/180, 4/40, 2/100)
LICENSE_AUDIT.md:159: 4. **Pydantic validation errors**: 5/180 (W5-T2), 4/40 (W5-T5), 2/100 (W5-T3) ...
---
(0 hits for 6/40 or 6 Pydantic)
```

No fixes needed for Step 5.

---

## Summary

| Step | Initial | Final | Commits |
|---|---|---|---|
| Step 1: Stale-marker grep | FAIL (7 hits) | PASS (0 hits) | `fix(verify.2)` (`8f16123`) |
| Step 2: pytest | FAIL (cache issue) → 66 | PASS (69 passed) | (no source fix needed; `-p no:cacheprovider` resolves cache) |
| Step 3: Paper compliance metric | FAIL (AssertionError) | PASS | `fix(verify.1)` (`2b8c667`) |
| Step 4: Authority-cell audit | PASS (no changes needed) | PASS | (no commits) |
| Step 5: Cross-file consistency | PASS (no changes needed) | PASS | (no commits) |

### Bonus fix (out-of-scope but found during verification)

| Commit | File | Change |
|---|---|---|
| `fix(verify.3)` (`147ed43`) | `README.md` | Unwrapped literal Python list syntax (`["..."]`) from 7 markdown lines that was introduced by commit `5e0919e` (L1+L2+L15-L18 metadata additions). Affected lines: L11/L13/L17/L19 (metadata table — 4 broken table rows), L335 (bullet), L341 (prose), L449 (multi-line block). After fix, README §0 metadata renders as a proper 12-row markdown table. |

### Final pytest count

**69 passed** (47 baseline + 6 Wave 6 G4 + 7 Wave 7 retry + 6 Wave 7 e2e + 3 Wave 7 follow-up `TestEvaluateBatchPerAxis`).

The 3-test delta vs the brief's expected 66 is from `commit e8a6133` (`feat(pae-4axis): Wave 5-1 - evaluate_batch_per_axis() + 3 pytest cases`), a Wave 7 follow-up that pre-existed in working tree and was committed during this session.

### Final commit log (Wave 4 verification only)

```
2b8c667 fix(verify.1): pae_evaluator.py - remove stale duplicate AXIS_TO_SUBPROMPTS
8f16123 fix(verify.2): README + REPRODUCE + adarubric-integration-target - sync stale metrics to gold.jsonl:1
147ed43 fix(verify.3): README - unwrap ["..."] Python list literal from 4 markdown lines
e8a6133 feat(pae-4axis): Wave 5-1 - evaluate_batch_per_axis() + 3 pytest cases (parallel Wave 7 follow-up, not Wave 4)
```

---

**Wave 4 verification: ✅ ALL 5 STEPS PASS — 40 gaps (Wave 1+2+3) verified without regression.**
