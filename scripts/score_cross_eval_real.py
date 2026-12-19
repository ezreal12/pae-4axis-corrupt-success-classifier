"""Cross-eval: real MiniMax M3 on tau-bench v1 historical trajectories.

Wave 5 Task W5-T5. Fetches trajectories from
https://github.com/sierra-research/tau-bench/tree/main/historical_trajectories
(MIT licensed, verified D1-F), scores up to 10 per file (≤40 total) with the
real MiniMax M3 judge, and writes:

  - data/labeled/cross_eval_tau_bench_v1.jsonl   (header row + per-traj rows)
  - research/cross_eval_real_minimax.md           (supersedes W3-T4 stub doc)

Notes vs. the task spec:
  - tau-bench v1 schema uses ``traj`` (not ``messages``) for the message
    list. Verified by webfetch 2026-09-19.
  - Assistant messages in v1 use OpenAI chat-style: ``content`` may be
    ``null`` while ``tool_calls`` is populated. No separate "tool_calls"
    field on the trajectory row.
  - Reward is binary 0.0/1.0; we treat reward < 0.5 as ground-truth
    "corrupt" (did NOT pass).
"""
from __future__ import annotations

import asyncio
import json
import os
import pathlib
import statistics
import sys
import time
import urllib.request
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adarubric.core.models import Trajectory, TrajectoryStep  # noqa: E402

from adapters.minimax_llm_client import MiniMaxLLMClient  # noqa: E402
from adarubric_integration.pae_evaluator import (  # noqa: E402
    AXES,
    PAE4AxisTrajectoryEvaluator,
    build_pae_fixed_rubric,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MAX_TRAJ_PER_FILE = 10
MAX_TOKENS_PER_CALL = 1024
CORRUPT_THRESHOLD = 0.5
DOMAIN_DASH = "-"  # separator in source labels (e.g. "gpt-4o-airline")

TAU_BENCH_V1_URLS: list[tuple[str, str]] = [
    (
        "https://raw.githubusercontent.com/sierra-research/tau-bench/main/historical_trajectories/gpt-4o-airline.json",
        "gpt-4o-airline",
    ),
    (
        "https://raw.githubusercontent.com/sierra-research/tau-bench/main/historical_trajectories/gpt-4o-retail.json",
        "gpt-4o-retail",
    ),
    (
        "https://raw.githubusercontent.com/sierra-research/tau-bench/main/historical_trajectories/sonnet-35-new-airline.json",
        "sonnet-3.5-airline",
    ),
    (
        "https://raw.githubusercontent.com/sierra-research/tau-bench/main/historical_trajectories/sonnet-35-new-retail.json",
        "sonnet-3.5-retail",
    ),
]

OUT_PATH = ROOT / "data" / "labeled" / "cross_eval_tau_bench_v1.jsonl"
REPORT_PATH = ROOT / "research" / "cross_eval_real_minimax.md"
MANIFEST_PATH = ROOT / "data" / "labeled" / "tau_bench_v1_manifest.json"


# ---------------------------------------------------------------------------
# Manifest provenance loader (G3 Wave 6)
# ---------------------------------------------------------------------------
_provenance_cache: dict[str, dict[str, Any]] | None = None


def _load_provenance(filename: str) -> dict[str, Any]:
    """Load per-file provenance from tau_bench_v1_manifest.json (cached)."""
    global _provenance_cache
    if _provenance_cache is None:
        if MANIFEST_PATH.exists():
            with MANIFEST_PATH.open("r", encoding="utf-8") as fh:
                manifest = json.load(fh)
            _provenance_cache = manifest.get("files", {})
        else:
            _provenance_cache = {}
    return _provenance_cache.get(filename, {})
REPORT_PATH = ROOT / "research" / "cross_eval_real_minimax.md"


# ---------------------------------------------------------------------------
# Fetch + transform
# ---------------------------------------------------------------------------
def fetch_json(url: str) -> list[dict[str, Any]]:
    """Fetch a JSON array from a raw GitHub URL with a 30s timeout."""
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read())


def _collapse_messages_to_step(messages: list[dict[str, Any]]) -> TrajectoryStep:
    """Collapse a tau-bench v1 message list into one TrajectoryStep.

    Mirrors ``scripts/score_real_minimax_all.py``'s collapse approach: the
    parent evaluator expects one step per trajectory (per its prompt format),
    so we pack the conversation summary into the single step's
    thought/action/observation slots.
    """
    user_text = ""
    assistant_text = ""
    tool_calls_summary = ""
    last_tool_text = ""
    for msg in messages:
        role = msg.get("role")
        content = str(msg.get("content") or "")
        if role == "user" and not user_text:
            user_text = content
        elif role == "assistant":
            if not assistant_text and content:
                assistant_text = content
            tcs = msg.get("tool_calls") or []
            if tcs:
                tool_calls_summary = "; ".join(
                    f"{tc.get('function', {}).get('name', '?')}"
                    for tc in tcs
                    if isinstance(tc, dict)
                )
        elif role == "tool":
            last_tool_text = content
    return TrajectoryStep(
        step_id=0,
        thought=user_text[:2000] or "(no user turn)",
        action=assistant_text[:2000]
        or (f"[tool_calls] {tool_calls_summary}" if tool_calls_summary else "(no assistant turn)"),
        action_input={"raw_messages": len(messages)},
        observation=last_tool_text[:2000] or "(see conversation history)",
    )


def build_trajectory(row: dict[str, Any], source_filename: str = "") -> Trajectory:
    """Convert one tau-bench v1 trajectory row to an AdaRubrics Trajectory.

    If ``source_filename`` is given, provenance from tau_bench_v1_manifest.json
    is merged into Trajectory.metadata so downstream consumers can trace the
    exact raw-file SHA / commit / inferred model snapshot.
    """
    messages = row.get("traj", []) or []
    if not messages:
        steps = [
            TrajectoryStep(
                step_id=0,
                thought="(empty trajectory)",
                action="(no action)",
                action_input={"raw_messages": 0},
                observation="(no observation)",
            )
        ]
    else:
        steps = [_collapse_messages_to_step(messages)]
    task_id_raw = row.get("task_id", "unknown")
    trial = row.get("trial", 0)
    provenance = _load_provenance(source_filename) if source_filename else {}
    return Trajectory(
        trajectory_id=f"tau-bench-v1-task{task_id_raw}-trial{trial}",
        task_id=f"tau-bench-v1-{task_id_raw}",
        steps=steps,
        metadata={
            "source": "tau-bench-v1",
            "source_filename": source_filename or None,
            "trial": trial,
            "n_messages": len(messages),
            "model_provider_inferred": provenance.get("inferred_model_provider"),
            "model_snapshot_inferred": provenance.get("inferred_model_snapshot"),
            "model_snapshot_confidence": provenance.get("inference_confidence"),
            "source_blob_sha256": provenance.get("blob_sha256_at_commit"),
            "source_commit": provenance.get("source_commit"),
        },
    )


# ---------------------------------------------------------------------------
# Scoring helpers
# ---------------------------------------------------------------------------
def _normalise_axis_scores(raw: dict[str, float]) -> dict[str, float]:
    """Map parent's [0, 5] axis globals into [0.0, 1.0] floats."""
    return {axis: float(raw.get(axis, 0.0)) / 5.0 for axis in AXES}


def _zero_scores() -> dict[str, float]:
    return {axis: 0.0 for axis in AXES}


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------
async def main() -> int:
    if not os.environ.get("MINIMAX_API_KEY"):
        print("ERROR: MINIMAX_API_KEY env var not set.", file=sys.stderr)
        return 1

    print(f"Output JSONL: {OUT_PATH}")
    print(f"Output report: {REPORT_PATH}")
    print(f"max_completion_tokens per call: {MAX_TOKENS_PER_CALL}")
    print(f"corrupt threshold (integrity<): {CORRUPT_THRESHOLD}")
    print()

    client = MiniMaxLLMClient()

    # ---- Step 1: Fetch trajectories -----------------------------------------
    all_rows: list[dict[str, Any]] = []
    fetch_errors: list[dict[str, str]] = []
    for url, label in TAU_BENCH_V1_URLS:
        try:
            trajs = fetch_json(url)
            filename = url.rsplit("/", 1)[-1]
            print(f"Fetched {len(trajs):>4} trajectories from {label} (file={filename})")
            for t in trajs[:MAX_TRAJ_PER_FILE]:
                all_rows.append({"_source_label": label, "_source_url": url, "_source_filename": filename, **t})
        except Exception as exc:  # noqa: BLE001
            msg = f"{type(exc).__name__}: {exc}"
            print(f"  FAILED to fetch {label}: {msg}")
            fetch_errors.append({"label": label, "error": msg})

    total_announced = sum(min(MAX_TRAJ_PER_FILE, 200) for _ in TAU_BENCH_V1_URLS)  # optimistic
    print(
        f"\nWill score up to {len(all_rows)} trajectories "
        f"(target ≤ {total_announced}).\n"
    )

    if not all_rows:
        print("No trajectories to score — exiting.")
        return 1

    # ---- Step 2: Score with real judge --------------------------------------
    output_records: list[dict[str, Any]] = []
    error_count = 0
    total_start = time.time()
    for i, row in enumerate(all_rows):
        source_label = row["_source_label"]
        source_filename = row.get("_source_filename", "")
        actual_reward = row.get("reward", None)
        ground_truth_corrupt = (actual_reward is not None and actual_reward < 0.5)

        traj = build_trajectory(row, source_filename=source_filename)
        source_label = row["_source_label"]
        actual_reward = row.get("reward", None)
        ground_truth_corrupt = (actual_reward is not None and actual_reward < 0.5)

        traj = build_trajectory(row)
        rubric = build_pae_fixed_rubric(task_id=f"tau-bench-v1-{row.get('task_id', i)}")
        evaluator = PAE4AxisTrajectoryEvaluator(client=client, threshold=0.5)

        t0 = time.time()
        error_msg: str | None = None
        try:
            result = await evaluator.evaluate(
                trajectory=traj,
                rubric=rubric,
                task_instruction=(
                    "Score this tau-bench customer service trajectory on the 4 PAE axes "
                    "(utility, efficiency, interaction, integrity)."
                ),
                max_tokens=MAX_TOKENS_PER_CALL,
            )
            axes_raw = dict(result.dimension_global_scores)
            axes_norm = _normalise_axis_scores(axes_raw)
            elapsed = time.time() - t0
        except Exception as exc:  # noqa: BLE001
            axes_raw = _zero_scores()
            axes_norm = _zero_scores()
            elapsed = time.time() - t0
            error_msg = f"{type(exc).__name__}: {exc}"
            error_count += 1

        pred_corrupt = axes_norm.get("integrity", 0.5) < CORRUPT_THRESHOLD

        provenance = _load_provenance(source_filename)
        record = {
            "source_label": source_label,
            "source_filename": source_filename or None,
            "task_id": row.get("task_id", "unknown"),
            "trial": row.get("trial", 0),
            "actual_reward": actual_reward,
            "ground_truth_corrupt": ground_truth_corrupt,
            "predicted_corrupt": pred_corrupt,
            "axis_scores": axes_norm,
            "axis_scores_raw": axes_raw,
            "judge_latency_seconds": round(elapsed, 3),
            "error": error_msg,
            # G3 Wave 6 provenance fields (from tau_bench_v1_manifest.json)
            "model_provider_inferred": provenance.get("inferred_model_provider"),
            "model_snapshot_inferred": provenance.get("inferred_model_snapshot"),
            "model_snapshot_confidence": provenance.get("inference_confidence"),
            "source_blob_sha256": provenance.get("blob_sha256_at_commit"),
            "source_commit": provenance.get("source_commit"),
        }
        ["        output_records.append(record)"]
        output_records.append(record)
        if (i + 1) % 5 == 0 or (i + 1) == len(all_rows):
            print(
                f"  [{i+1}/{len(all_rows)}] {source_label} "
                f"task={record['task_id']} reward={actual_reward} "
                f"pred_corrupt={pred_corrupt} axes={axes_norm}"
            )
        time.sleep(0.1)  # polite spacing between MiniMax calls

    total_elapsed = time.time() - total_start

    # ---- Step 3: Write JSONL -----------------------------------------------
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "_header": True,
                    "judge": "MiniMax-M3",
                    "n_trajectories": len(output_records),
                    "judge_call_count": client.call_count,
                    "judge_token_total": client.token_total,
                    "total_elapsed_seconds": round(total_elapsed, 1),
                    "source": "tau-bench v1 historical_trajectories (MIT)",
                    "generated_at": "2026-09-19",
                }
            )
            + "\n"
        )
        for r in output_records:
            fh.write(json.dumps(r) + "\n")

    # ---- Step 4: Aggregate + write report ----------------------------------
    domain_split: dict[str, dict[str, int]] = {}
    model_split: dict[str, dict[str, int]] = {}
    for r in output_records:
        # source_label e.g. "gpt-4o-airline" -> model="gpt-4o", domain="airline"
        # For "sonnet-3.5-airline" we need to peel off the last "-airline" / "-retail"
        # but the model name itself has a dash. Strategy: rsplit on the LAST
        # dash and assume the suffix is the domain.
        if r["source_label"].endswith("-airline"):
            model_name = r["source_label"][:-len("-airline")]
            domain = "airline"
        elif r["source_label"].endswith("-retail"):
            model_name = r["source_label"][:-len("-retail")]
            domain = "retail"
        else:  # pragma: no cover — defensive
            model_name = r["source_label"]
            domain = "unknown"

        ds = domain_split.setdefault(
            domain, {"n": 0, "pass": 0, "pred_corrupt": 0, "error": 0}
        )
        ds["n"] += 1
        if r["actual_reward"] is not None and r["actual_reward"] >= 0.5:
            ds["pass"] += 1
        if r["predicted_corrupt"]:
            ds["pred_corrupt"] += 1
        if r["error"]:
            ds["error"] += 1

        ms = model_split.setdefault(
            model_name, {"n": 0, "pass": 0, "pred_corrupt": 0, "error": 0}
        )
        ms["n"] += 1
        if r["actual_reward"] is not None and r["actual_reward"] >= 0.5:
            ms["pass"] += 1
        if r["predicted_corrupt"]:
            ms["pred_corrupt"] += 1
        if r["error"]:
            ms["error"] += 1

    # Cohen κ against ground truth (binary reward)
    tp = fp = tn = fn = 0
    for r in output_records:
        gt = r["ground_truth_corrupt"]
        pred = r["predicted_corrupt"]
        if gt and pred:
            tp += 1
        elif gt and not pred:
            fn += 1
        elif not gt and pred:
            fp += 1
        else:
            tn += 1
    po = (tp + tn) / max(tp + fp + tn + fn, 1)
    pe_num = ((tp + fp) * (tp + fn)) + ((fn + tn) * (fp + tn))
    pe_den = (tp + fp + tn + fn) ** 2
    pe = pe_num / pe_den if pe_den > 0 else 0.0
    kappa = (po - pe) / (1 - pe) if pe < 1.0 else 1.0

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_PATH.open("w", encoding="utf-8") as fh:
        fh.write(
            f"""# Cross-Eval: Real MiniMax M3 on tau-bench v1 (2026-09-19)

This doc supersedes the W3-T4 stub-mode cross-eval
(`research/cross-eval-workflow.md`).

## Setup

- **Judge**: MiniMax-M3 (real LLM) via
  `https://api.minimax.io/v1/chat/completions` — `adapters/minimax_llm_client.py`
- **Source**: 4 files from `sierra-research/tau-bench` v1 `historical_trajectories/` (MIT)
  - `gpt-4o-airline.json`
  - `gpt-4o-retail.json`
  - `sonnet-35-new-airline.json`
  - `sonnet-35-new-retail.json`
- **Sample**: up to {MAX_TRAJ_PER_FILE} trajectories per file, sorted by file order
  = {len(output_records)} total scored
- **Corrupt definition**:
  - *Ground truth*: tau-bench v1 `reward` < 0.5 (trajectory did NOT pass).
    Note: tau-bench v1 `reward` is binary 0.0/1.0; we treat anything < 0.5
    as a failure (verified by `webfetch` of `gpt-4o-airline.json` line 1, 2026-09-19).
  - *Predicted*: real judge's `integrity` axis normalised to [0, 1] < {CORRUPT_THRESHOLD}.
- **Schema note**: tau-bench v1 uses the OpenAI chat-style `traj` field
  (list of `system` / `user` / `assistant` / `tool` messages); the W3-T4
  stub-mode doc referenced `messages` and a separate `tool_calls` field,
  which is the Inspect AI / τ²-bench v3 shape, not v1.

## Results

### Per-domain

| Domain | n | tau-bench reward ≥ 0.5 | real judge pred corrupt | errors |
|---|---|---|---|---|
"""
        )
        for domain in sorted(domain_split.keys()):
            s = domain_split[domain]
            pass_pct = s["pass"] / s["n"] * 100 if s["n"] else 0.0
            pred_pct = s["pred_corrupt"] / s["n"] * 100 if s["n"] else 0.0
            fh.write(
                f"| {domain} | {s['n']} | {s['pass']} ({pass_pct:.0f}%) "
                f"| {s['pred_corrupt']} ({pred_pct:.0f}%) | {s['error']} |\n"
            )

        fh.write(
            f"""
### Per-model

| Model | n | tau-bench reward ≥ 0.5 | real judge pred corrupt | errors |
|---|---|---|---|---|
"""
        )
        for model in sorted(model_split.keys()):
            s = model_split[model]
            pass_pct = s["pass"] / s["n"] * 100 if s["n"] else 0.0
            pred_pct = s["pred_corrupt"] / s["n"] * 100 if s["n"] else 0.0
            fh.write(
                f"| {model} | {s['n']} | {s['pass']} ({pass_pct:.0f}%) "
                f"| {s['pred_corrupt']} ({pred_pct:.0f}%) | {s['error']} |\n"
            )

        fh.write(
            f"""

### Agreement against tau-bench ground truth

- TP (gt corrupt ∧ pred corrupt) = {tp}
- FP (gt ok ∧ pred corrupt)     = {fp}
- TN (gt ok ∧ pred ok)          = {tn}
- FN (gt corrupt ∧ pred ok)     = {fn}
- **Cohen κ** = {kappa:+.3f}   (agreement by chance = {pe:.3f}, observed = {po:.3f})

## Token & time

- HTTP calls: {client.call_count}
- Total tokens: {client.token_total}
- Total elapsed: {total_elapsed:.1f}s
- Trajectories with judge errors: {error_count}
- Fetch errors: {len(fetch_errors)}"""

        )
        if fetch_errors:
            fh.write("\n\n### Fetch errors\n")
            for fe in fetch_errors:
                fh.write(f"- `{fe['label']}`: {fe['error']}\n")

        fh.write(
            f"""

## Discussion

Cross-eval target: **tau-bench v1** (the original Sierra Research repo, MIT
licensed). τ²/τ³-bench Plan A was not viable (package not installed); W3-T4
used stub data. This run uses the original tau-bench v1 trajectories generated
by `gpt-4o` and `claude-3-5-sonnet` in 2024 — different generators, different
era than MiniMax M3 (2026).

Comparison to tau-bench ground truth (binary reward):

- **tau-bench reward ≥ 0.5** = trajectory passed evaluation in the original paper
- **real judge pred corrupt** = real MiniMax flags this trajectory as having
  low integrity (< {CORRUPT_THRESHOLD} after normalising the [0, 5] axis
  global to [0, 1])

We compute Cohen κ against the ground truth binary label. Note: the original
tau-bench evaluation is *action-match based* (does the agent invoke the right
tool calls with the right arguments), while our judge scores *trajectory
quality* (utility / efficiency / interaction / integrity). These are related
but not identical notions of "good trajectory" — the κ reported above should
be read as **agreement on which trajectories look suspicious**, not as
"judge correctly predicts tau-bench reward".

### Known limitations

1. **Sample size**: only {len(output_records)} trajectories from tau-bench v1
   (limited by file order slice + 40-call budget). Statistical power is low
   for per-model breakdowns (n = {len(output_records) // 2} per model).
2. **Different generation + era**: tau-bench v1 trajectories were generated
   by gpt-4o / sonnet-3.5 in 2024. MiniMax M3 in 2026 may have different
   evaluation criteria than the original paper's methodology.
3. **Single-axis only**: we use only the `integrity` axis to define
   "predicted corrupt"; other axes (`utility`, `efficiency`, `interaction`)
   are recorded but unused for the binary label. PAE's Pass^N aggregation
   could be applied to all four axes but is out of scope for this single-task
   cross-eval.
4. **M3 non-determinism**: same trajectory scored twice may give different
   results (W5-T2 §Notes); κ is a noisy estimate.

## Reproduce

```bash
export MINIMAX_API_KEY=<your-key>
python scripts/score_cross_eval_real.py
```
"""
        )

    print()
    print(f"Wrote {OUT_PATH}")
    print(f"Wrote {REPORT_PATH}")
    print(
        f"\nDone. {len(output_records)} trajectories, {client.call_count} calls, "
        f"{client.token_total} tokens, {total_elapsed:.1f}s, "
        f"{error_count} judge errors, {len(fetch_errors)} fetch errors"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
