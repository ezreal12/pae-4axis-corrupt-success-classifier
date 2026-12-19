# VERIFY_PROCEDURE.md — Wave D Runbook

> Wave E runbook for executing deferred Wave D items.
> Date: 2026-09-21 · Branch: `sf-bisim-v02` · HEAD: `38177f5` (per git rev-parse HEAD 2026-09-24)

## §A. Wave D.1 — semaphore cap=20 re-benchmark

### A.1 Pre-conditions
Run `scripts/verify_d1_semaphore.ps1` first. It checks env, deps, data, and script syntax WITHOUT calling the live API.

```powershell
$env:MINIMAX_API_KEY = "<your-key>"   # https://api.minimax.io
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify_d1_semaphore.ps1
# Expect: VERDICT=D1-PRECONDITIONS-PASS, exit 0
```

### A.2 Full re-benchmark (live API, ~30 min wall-clock, ~$0.05 cost)
```powershell
$env:MINIMAX_API_KEY = "<your-key>"
$env:PAE_PER_AXIS = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
cd "<LOCAL_PATH>"
python scripts/score_real_minimax_180_batch.py
```

### A.3 Success criteria
| Metric | Baseline (Wave 5-2, cap=5) | Pass threshold (Wave D.1, cap=20) |
|---|---|---|
| `total_elapsed_seconds` | 1771.3 | < 600 (~3x speedup min) |
| `error_count` (per-trajectory) | 0/180 | 0/180 |
| `per_call_error_count` | 9/720 (1.25%) | 9/720 ±2 (1.25% ±0.3%) |
| `judge_total_tokens` | 1,542,108 | 1,542,108 ±5% (similar throughput) |

If PASS, update `README.md §9.9` with new wall-clock and commit `docs(pae-4axis): Wave D.1 - semaphore re-benchmark results`.

If FAIL (wall-clock ≈ 1771s), the semaphore cap=20 didn't deliver. Open a new Wave D.5 to investigate (potential causes: MiniMax M3 rate limit, asyncio event loop overhead).

## §B. Wave D.2 — per-call Pydantic metadata propagation

**Status**: ✅ **Resolved by Wave E.3** (commit pending). The `TrajectoryEvaluation.metadata.axis_error_count` and `axis_placeholder_count` fields are now propagated to per-record JSONL output by `scripts/score_real_minimax_180_batch.py`. Header aggregate `per_call_error_count` and `per_call_placeholder_count` fields also added.

Verify with: `pytest tests/test_score_180_batch_metadata.py -v` (expect 4 PASS).

## §C. Wave D.3 — AUC ≥ 0.8 on full 540-trajectory mix

**Status**: ⏸ **DEFERRED** (2-3 days data acquisition + ~$5+ cost). See `WAVE_D_FOLLOWUP_NOTE.md` §3 for full procedure.

Required data:
- τ²-bench self-gen 135 trajectories (3 models × 50 tasks × 2 domains)
- ATBench 150 trajectories (8 risk_source → PAE sub-metric mapping)
- PolicyTraj-20K 150 trajectories (clause-level policy violations)
- tau-bench v1 105 trajectories (test set)
- 80 human-labeled gold trajectories (Cohen κ validation)

After data acquisition:
```powershell
python scripts/build_synthetic_gold.py
python scripts/score_real_minimax_gold.py
# Last stdout line: auc=<number>
# PASS if auc >= 0.8 (current best: 0.6880 @ partial cohort 325/540)
```

## §D. Wave D.4 — research/ subdirectory historical doc cleanup

**Status**: ⏸ **DEFERRED** (cosmetic; no production impact).

Cleanup targets (15 files):
- HANDOFF.md (7 dangling cites)
- PLAN.md (6 dangling cites)
- PROD_READY.md (2 dangling cites)
- scope.md (1 dangling cite)
- research/ALL_RESOLUTION_METHODS_INDEX.md, gap_h1_resolution_method.md, P0/P1/P2_RESOLUTION_METHODS.md, wave6_g4_real_eval_result.md (15 cites)

Suggested procedure: archive to `research/archive/` with a note pointing to the authoritative source.

## §E. How to invoke Wave E infrastructure

### E.1 5-step gate verifier (no live API)
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify_5step_gate.ps1
# Expect: VERDICT=ALL-5-STEPS-PASS, exit 0
# 5 steps: pytest / surface artifacts / call-site / JSONL integrity / cross-file Pydantic sync
```

### E.2 Wave D.1 pre-condition gate (no live API)
See §A.1 above.

### E.3 Test runner
```powershell
pytest tests/ -q -p no:cacheprovider
# Expect: 140 passed (per snapshot.json pytest_count 2026-09-24)
```

## §F. Quick reference — what each script does

| Script | Purpose | API call? |
|---|---|---|
| `scripts/verify_5step_gate.ps1` | 5-step gate template execution | No |
| `scripts/verify_d1_semaphore.ps1` | Wave D.1 pre-condition check | No |
| `scripts/score_real_minimax_180_batch.py` | 180-traj batch eval | Yes (needs API key) |
| `scripts/score_real_minimax_all.py` | Single-trajectory eval | Yes |
| `scripts/score_real_minimax_gold.py` | AUC on gold set | Yes |
| `scripts/score_cross_eval_real.py` | τ-bench v1 cross-eval | Yes |
| `scripts/pass_n_threshold_sweep.py` | Threshold sensitivity sweep | Yes |
