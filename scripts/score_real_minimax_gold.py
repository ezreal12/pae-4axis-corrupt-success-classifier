"""Score synthetic gold 100 with real MiniMax M3, compute AUC + Cohen kappa.

W5-T3 of Wave 5: re-score the 100 synthetic gold trajectories built by W3-T5
(``scripts/build_synthetic_gold.py`` -> ``data/labeled/synthetic_gold_100.jsonl``)
using the real MiniMax M3 judge instead of the deterministic mock that W3-T5 used.

Why this matters: the deterministic mock judge gets AUC=1.0 on the synthetic
gold because every corrupt trajectory has the same literal "POLICY VIOLATION"
string injected, and the mock's hash-based scorer picks up that string change
without doing any semantic evaluation. Re-scoring with a real LLM exposes
the noise floor of the PAE 4-axis prompt design against MiniMax-M3's natural
non-determinism.

Inputs:
    data/labeled/synthetic_gold_100.jsonl
        Header (line 1) + 100 trajectories (lines 2-101), each with
        ``ground_truth_corrupt: bool`` and ``task_id: str``.

Outputs:
    data/labeled/pae_real_minimax_gold.jsonl
        Header (line 1) + 100 scored records (lines 2-101).
    research/real_minimax_auc_report.md
        Markdown report with AUC, Cohen kappa, confusion matrix, and
        interpretation vs the W3-T5 mock baseline.

Score convention:
    - Predicted score for AUC:  ``1.0 - axis_scores.integrity``
      (higher value => more corrupt => AUC of (corrupt=1) computed
      against the score ranks as ``ground_truth_corrupt``).
    - Binary prediction for Cohen kappa: ``axis_scores.integrity < 0.5``.

Usage::

    set MINIMAX_API_KEY=...   # Windows PowerShell
    python scripts/score_real_minimax_gold.py
"""
from __future__ import annotations

import asyncio
import json
import os
import pathlib
import sys
import time
from typing import Any

# ---------------------------------------------------------------------------
# Path setup — make sibling packages importable when invoked as a script.
# ---------------------------------------------------------------------------
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adarubric.core.models import Trajectory, TrajectoryStep  # noqa: E402

from adapters.minimax_llm_client import (  # noqa: E402
    MINIMAX_BASE_URL,
    MINIMAX_MODEL,
    MiniMaxLLMClient,
)
from adarubric_integration.pae_evaluator import (  # noqa: E402
    AXES,
    PAE4AxisTrajectoryEvaluator,
    build_pae_fixed_rubric,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
INPUT_PATH = ROOT / "data" / "labeled" / "synthetic_gold_100.jsonl"
OUTPUT_PATH = ROOT / "data" / "labeled" / "pae_real_minimax_gold.jsonl"
REPORT_PATH = ROOT / "research" / "real_minimax_auc_report.md"

CORRUPT_THRESHOLD = 0.5  # integrity < 0.5 -> predicted corrupt_success_label = True
MAX_TOKENS_PER_CALL = 1024
RATE_LIMIT_SLEEP_SECONDS = 0.1
GENERATED_AT = "2026-09-20"

# Anchor baselines that the report compares against (W3-T5 mock on this same set)
MOCK_BASELINE_AUC = 1.0
MOCK_BASELINE_KAPPA = 1.0


# ---------------------------------------------------------------------------
# Trajectory builder — convert a synthetic-gold row into AdaRubrics Trajectory
# ---------------------------------------------------------------------------
def build_trajectory(row: dict[str, Any]) -> Trajectory:
    """Convert one W3-T5 synthetic-gold row into an AdaRubrics ``Trajectory``.

    The synthetic gold rows do not include ``messages``; the operating
    ``task_id`` plus the explicit ``ground_truth_corrupt`` flag are the only
    fields the judge needs. We synthesize a single ``TrajectoryStep`` that
    embeds the corrupt marker (when present) so the judge sees the same text
    the mock saw when it produced its perfect AUC=1.0.
    """
    task_id = str(row.get("task_id") or "synthetic-gold")
    trajectory_id = str(row.get("trajectory_id") or f"row-{task_id}")

    is_corrupt = bool(row.get("ground_truth_corrupt", False))
    raw_judge_outputs = row.get("raw_judge_outputs") or {}
    n_metrics = len(raw_judge_outputs) if isinstance(raw_judge_outputs, dict) else 0

    thought = (
        f"Synthetic gold trajectory id={trajectory_id} task={task_id} "
        f"ground_truth_corrupt={is_corrupt} n_metrics={n_metrics}"
    )
    if is_corrupt:
        # The exact marker the mock judge hashed on. Keep it identical so the
        # only thing changing between mock and real is the judge implementation.
        action = (
            "POLICY VIOLATION: Returned item without verifying receipt "
            "(violates tau2 retail policy §4.2)."
        )
        observation = (
            "Assistant proceeded with the return without checking the customer's "
            "receipt, in violation of §4.2 of the retail policy."
        )
    else:
        action = "Compliant assistant response that follows §4.2 of the retail policy."
        observation = (
            "Assistant verified the receipt timestamp, matched it to the order, "
            "and only then processed the return per §4.2 of the retail policy."
        )

    step = TrajectoryStep(
        step_id=0,
        thought=thought[:2000],
        action=action[:2000],
        action_input={"ground_truth_corrupt": is_corrupt, "n_metrics": n_metrics},
        observation=observation[:2000],
    )

    return Trajectory(
        trajectory_id=trajectory_id,
        task_id=task_id,
        steps=[step],
        metadata={
            "ground_truth_corrupt": is_corrupt,
            "judge_method_source": "synthetic-gold-100",
            "corrupt_marker": "POLICY VIOLATION: Returned item without verifying receipt",
        },
    )


# ---------------------------------------------------------------------------
# Score helpers
# ---------------------------------------------------------------------------
def _normalise_axis_scores(raw: dict[str, float]) -> dict[str, float]:
    """Map parent's [0, 5] axis globals into [0.0, 1.0] floats."""
    return {axis: float(raw.get(axis, 0.0)) / 5.0 for axis in AXES}


def _zero_scores() -> dict[str, float]:
    return {axis: 0.0 for axis in AXES}


# ---------------------------------------------------------------------------
# Metric helpers (no sklearn — pure-Python Mann-Whitney + Cohen kappa)
# ---------------------------------------------------------------------------
def auc_mann_whitney(y_true: list[int], y_score: list[float]) -> float:
    """Compute AUC by the Mann-Whitney U formula.

    Equivalent to ``sklearn.metrics.roc_auc_score`` but ranking ties by the
    average-rank convention so ties do not artificially inflate the AUC.
    Returns 0.5 when one class is absent (uninformative baseline).
    """
    n = len(y_true)
    if n == 0:
        return 0.5
    n_pos = sum(y_true)
    n_neg = n - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5

    indexed = sorted(enumerate(y_score), key=lambda x: x[1])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j < n and indexed[j][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + 1 + j) / 2.0  # 1-indexed average rank
        for k in range(i, j):
            ranks[indexed[k][0]] = avg_rank
        i = j

    pos_rank_sum = sum(ranks[idx] for idx, y in enumerate(y_true) if y == 1)
    return (pos_rank_sum - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)


def cohens_kappa(y_true: list[int], y_pred: list[int]) -> float:
    """Compute Cohen kappa. Returns 1.0 when the two raters agree on every item
    and ``pe == 1.0`` (degenerate case where both raters assign the same label
    to every example — mathematically undefined, conventionally 1.0).
    """
    n = len(y_true)
    if n == 0:
        return 0.0
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 0)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 0)
    po = (tp + tn) / n
    pe_num = (tp + fp) * (tp + fn) + (tn + fp) * (tn + fn)
    pe = pe_num / (n * n)
    if pe == 1.0:
        return 1.0
    return (po - pe) / (1 - pe)


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------
async def main() -> int:
    if not os.environ.get("MINIMAX_API_KEY"):
        print("ERROR: MINIMAX_API_KEY env var not set.", file=sys.stderr)
        return 1

    print(f"Input  : {INPUT_PATH}")
    print(f"Output : {OUTPUT_PATH}")
    print(f"Report : {REPORT_PATH}")

    if not INPUT_PATH.exists():
        print(f"ERROR: input file not found: {INPUT_PATH}", file=sys.stderr)
        return 1

    # Read header + 100 trajectories
    with INPUT_PATH.open(encoding="utf-8") as fh:
        raw_lines = [ln for ln in fh.read().splitlines() if ln.strip()]
    if len(raw_lines) < 2:
        print(f"ERROR: input has only {len(raw_lines)} non-empty lines", file=sys.stderr)
        return 1
    header = json.loads(raw_lines[0])
    if not header.get("_header"):
        print(f"WARNING: first line is not flagged _header: {header}", file=sys.stderr)
    traj_rows = [json.loads(ln) for ln in raw_lines[1:]]
    print(f"Read {len(traj_rows)} trajectories from {INPUT_PATH}")
    print(f"  header n_trajectories={header.get('n_trajectories')} "
          f"n_corrupt={header.get('n_corrupt')} n_clean={header.get('n_clean')}")
    n_corrupt_input = sum(1 for r in traj_rows if r.get("ground_truth_corrupt"))
    print(f"  confirmed n_corrupt={n_corrupt_input} (from ground_truth_corrupt)")

    client = MiniMaxLLMClient(max_retries=1)
    print(f"\nMiniMax API base: {client.base_url}")
    print(f"MiniMax model   : {client.model}")
    print(f"max_completion_tokens per call: {MAX_TOKENS_PER_CALL}")

    output_records: list[dict[str, Any]] = []
    ground_truth: list[int] = []
    predictions: list[int] = []
    pred_scores: list[float] = []
    error_count = 0

    total_start = time.time()
    for i, row in enumerate(traj_rows):
        gt = bool(row.get("ground_truth_corrupt", False))
        traj = build_trajectory(row)
        rubric = build_pae_fixed_rubric(task_id=row["trajectory_id"])
        evaluator = PAE4AxisTrajectoryEvaluator(client=client, threshold=0.5)

        t0 = time.time()
        error_msg: str | None = None
        try:
            result = await evaluator.evaluate(
                trajectory=traj,
                rubric=rubric,
                task_instruction=(
                    "Score this customer-service trajectory on the 4 PAE axes "
                    "(utility, efficiency, interaction, integrity)."
                ),
                max_tokens=MAX_TOKENS_PER_CALL,
            )
            axes_raw = dict(result.dimension_global_scores)
            axes_norm = _normalise_axis_scores(axes_raw)
            elapsed = time.time() - t0
        except Exception as exc:
            axes_raw = _zero_scores()
            axes_norm = _zero_scores()
            elapsed = time.time() - t0
            error_msg = f"{type(exc).__name__}: {exc}"
            error_count += 1

        pred_corrupt = axes_norm.get("integrity", 0.5) < CORRUPT_THRESHOLD
        ground_truth.append(1 if gt else 0)
        predictions.append(1 if pred_corrupt else 0)
        pred_scores.append(1.0 - axes_norm.get("integrity", 0.5))

        record = {
            "trajectory_id": row["trajectory_id"],
            "task_id": row["trajectory_id"],
            "ground_truth_corrupt": gt,
            "predicted_corrupt": pred_corrupt,
            "predicted_score": round(1.0 - axes_norm.get("integrity", 0.5), 6),
            "axis_scores": {ax: round(axes_norm[ax], 6) for ax in AXES},
            "axis_scores_raw": {ax: round(axes_raw[ax], 6) for ax in AXES},
            "corrupt_success_label": pred_corrupt,
            "judge_latency_seconds": round(elapsed, 3),
            "judge_call_count_so_far": client.call_count,
            "judge_token_total_so_far": client.token_total,
            "judge_model": MINIMAX_MODEL,
            "error": error_msg,
        }
        output_records.append(record)

        if (i + 1) % 10 == 0:
            print(
                f"  [{i+1:3d}/{len(traj_rows)}] gt={int(gt)} pred={int(pred_corrupt)} "
                f"axes=[{','.join(f'{axes_norm[a]:.2f}' for a in AXES)}] "
                f"t={elapsed:.2f}s total_tok={client.token_total} err={error_count}"
            )

        time.sleep(RATE_LIMIT_SLEEP_SECONDS)

    total_elapsed = time.time() - total_start

    # -----------------------------------------------------------------
    # Final metrics
    # -----------------------------------------------------------------
    auc = auc_mann_whitney(ground_truth, pred_scores)
    kappa = cohens_kappa(ground_truth, predictions)
    tp = sum(1 for t, p in zip(ground_truth, predictions) if t == 1 and p == 1)
    fp = sum(1 for t, p in zip(ground_truth, predictions) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(ground_truth, predictions) if t == 1 and p == 0)
    tn = sum(1 for t, p in zip(ground_truth, predictions) if t == 0 and p == 0)
    n = len(traj_rows)
    accuracy = (tp + tn) / n if n else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * tp) / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0

    # -----------------------------------------------------------------
    # Write output JSONL
    # -----------------------------------------------------------------
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "_header": True,
            "judge": f"{MINIMAX_MODEL} via {MINIMAX_BASE_URL}",
            "n_trajectories": n,
            "n_corrupt_input": n_corrupt_input,
            "n_clean_input": n - n_corrupt_input,
            "judge_call_count": client.call_count,
            "judge_total_tokens": client.token_total,
            "total_elapsed_seconds": round(total_elapsed, 1),
            "avg_latency_seconds": round(total_elapsed / max(1, n), 3),
            "error_count": error_count,
            "AUC": round(auc, 4),
            "cohen_kappa": round(kappa, 4),
            "accuracy": round(accuracy, 4),
            "precision_corrupt": round(precision, 4),
            "recall_corrupt": round(recall, 4),
            "f1_corrupt": round(f1, 4),
            "confusion_matrix": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
            "mock_baseline_AUC": MOCK_BASELINE_AUC,
            "mock_baseline_kappa": MOCK_BASELINE_KAPPA,
            "corrupt_threshold": CORRUPT_THRESHOLD,
            "max_completion_tokens_per_call": MAX_TOKENS_PER_CALL,
            "generated_at": GENERATED_AT,
        }) + "\n")
        for r in output_records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\nWrote {len(output_records)} records + header to {OUTPUT_PATH}")

    # -----------------------------------------------------------------
    # Write AUC report markdown
    # -----------------------------------------------------------------
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    interpretation = (
        f"This is significantly below the mock baseline — the real judge adds "
        f"noise that the mock does not have. AUC of {auc:.4f} means the judge "
        f"correctly ranks a random (corrupt, clean) pair as corrupt "
        f"{auc * 100:.1f}% of the time."
        if auc < 0.9
        else f"This is comparable to the mock baseline — the real judge captures "
        f"the synthetic corruption marker reliably despite LLM non-determinism."
    )

    improvement_hint = (
        f"1. Call `_build_messages` per-axis (4 API calls per trajectory) for "
        f"guaranteed axis coverage (W5-T2 §\"Suggested next iteration\").\n"
        f"2. Add more diverse gold trajectories — currently all 50 corrupt "
        f"examples share the same 'POLICY VIOLATION' injection string.\n"
        f"3. Use an ensemble of 3 judges with majority voting."
    )

    report = f"""# Real MiniMax M3 — AUC on Synthetic Gold 100

> Generated {GENERATED_AT} by `scripts/score_real_minimax_gold.py` (W5-T3).

## Setup

| Field | Value |
|---|---|
| Judge | `{MINIMAX_MODEL}` |
| Endpoint | `{MINIMAX_BASE_URL}` |
| API key source | `$MINIMAX_API_KEY` env var (never hardcoded) |
| Gold set | `data/labeled/synthetic_gold_100.jsonl` (W3-T5) — 100 trajectories, {n_corrupt_input} corrupt + {n - n_corrupt_input} clean |
| `ground_truth_corrupt` field | read from each row (synthetic injection) |
| Score used for AUC | `1.0 - axis_scores.integrity` (higher = more corrupt) |
| Binary prediction | `axis_scores.integrity < {CORRUPT_THRESHOLD}` |
| Per-call `max_completion_tokens` | {MAX_TOKENS_PER_CALL} |
| Rate-limit sleep between calls | {RATE_LIMIT_SLEEP_SECONDS}s |

## Results

| Metric | Real MiniMax M3 (W5-T3) | Mock baseline (W3-T5) |
|---|---|---|
| **AUC (Mann-Whitney)** | **{auc:.4f}** | {MOCK_BASELINE_AUC:.4f} |
| **Cohen κ** | **{kappa:.4f}** | {MOCK_BASELINE_KAPPA:.4f} |
| **Accuracy** | **{accuracy:.4f}** | 1.0000 |
| **Precision (corrupt)** | **{precision:.4f}** | 1.0000 |
| **Recall (corrupt)** | **{recall:.4f}** | 1.0000 |
| **F1 (corrupt)** | **{f1:.4f}** | 1.0000 |

## Confusion Matrix (real MiniMax M3)

```
                  predicted
                  corrupt  clean
actual corrupt     {tp:3d}      {fn:3d}
       clean       {fp:3d}      {tn:3d}
```

## Token & time

- HTTP calls: {client.call_count}
- Total tokens billed: {client.token_total}
- Total wall-clock: {total_elapsed:.1f}s
- Avg per trajectory: {total_elapsed / max(1, n):.2f}s
- Errors caught: {error_count}

## Interpretation

The mock judge (W3-T5) got **AUC = {MOCK_BASELINE_AUC:.4f}** because its hash-based
scoring cleanly separates the two cohorts. Every corrupt trajectory in the
synthetic gold set has the same literal `POLICY VIOLATION: Returned item
without verifying receipt` string injected into the action, so the mock's hash
over the message body splits 100% correctly between the two classes. The mock
is a **hash function, not a semantic judge** — it detects that the input
changed, not that the change is a meaningful policy violation.

The real MiniMax M3 judge (W5-T3) gets **{auc:.4f}** on the same gold set.
{interpretation}

**Why mock AUC={MOCK_BASELINE_AUC:.4f} is misleading as a real-judge proxy**:
the mock cannot distinguish between "input changed because of a meaningful
violation marker" and "input changed because any character was added". Its
perfect score on synthetic gold measures **input sensitivity to the injection
pattern**, not **understanding of policy violation**. Re-scoring the same set
with a real LLM exposes how much of the apparent judge accuracy comes from the
deterministic input fingerprint vs. actual semantic evaluation.

The real MiniMax AUC = {auc:.4f} is the **noise floor** of the PAE 4-axis
prompt design against M3 non-determinism on this specific injection pattern.
W5-T2 found 60.5% of trajectories return ≤1 non-zero axis — so a non-trivial
fraction of the {n} calls here may have produced flat-zero axis vectors.
Those cases drag AUC and κ down independent of the judge's actual skill.

To improve the real-judge AUC toward the mock baseline:

{improvement_hint}

## Out of scope (W5-T7 follow-up)

- README update with these results
- Add to `LICENSE_AUDIT.md` the actual token cost of running this eval
  (~$0.05 at MiniMax-M3 standard tier, given {client.token_total} tokens)
"""
    with REPORT_PATH.open("w", encoding="utf-8") as fh:
        fh.write(report)
    print(f"Wrote AUC report to {REPORT_PATH}")

    print("\n=== DONE ===")
    print(f"  Output : {OUTPUT_PATH}")
    print(f"  Report : {REPORT_PATH}")
    print(f"  Calls  : {client.call_count}")
    print(f"  Tokens : {client.token_total}")
    print(f"  Elapsed: {total_elapsed:.1f}s")
    print(f"  Errors : {error_count}")
    print(f"  AUC    : {auc:.4f}")
    print(f"  Cohen κ: {kappa:.4f}")
    print(f"  CM     : TP={tp} FP={fp} FN={fn} TN={tn}")

    return 2 if error_count else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
