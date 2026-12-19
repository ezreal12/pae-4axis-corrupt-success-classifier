"""Mock judge script used by test_subprocess_wiring.py.

Behaves like `scripts/score_one_trajectory_real.py` but writes canned
JSONL output to `tests/fixtures/_mock_evidence.jsonl` (NOT to the real
`data/labeled/evidence_real_minimax_first.jsonl` path) without calling
the real MiniMax API. Avoids any network access so CI / unit tests are
deterministic and offline-safe.

Behaviour is controlled by environment variables:
- MOCK_JUDGE_FAIL=1          -> exit code 2 (simulates subprocess error)
- MOCK_JUDGE_NO_EVIDENCE=1  -> exit code 0 but skip writing evidence file
- MOCK_JUDGE_AXES="0.9,0.8,0.7,0.6" -> override axis scores (default 0.8,0.8,0.8,0.8)
- MOCK_JUDGE_EVIDENCE=/path -> override evidence output path

The tool (pae_opencode_tool._run_real_judge_subprocess) reads the
evidence file from its hardcoded path; we therefore override that
behaviour by having the tool honour the same env var, OR by writing to
the default path. For simplicity and clarity, this mock writes to a
fixture-local path AND the tool reads the same env-overridable path.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE_PATH = Path(os.environ.get("MOCK_JUDGE_EVIDENCE", "/tmp/mock_judge_evidence.jsonl"))


def main() -> int:
    if os.environ.get("MOCK_JUDGE_FAIL") == "1":
        print("ERROR: simulated subprocess failure", file=sys.stderr)
        return 2

    raw_axes = os.environ.get("MOCK_JUDGE_AXES", "0.8,0.8,0.8,0.8")
    parts = [float(p.strip()) for p in raw_axes.split(",")]
    if len(parts) != 4:
        print("ERROR: MOCK_JUDGE_AXES must have 4 comma-separated values", file=sys.stderr)
        return 2
    axes = dict(zip(["utility", "efficiency", "interaction", "integrity"], parts))

    if os.environ.get("MOCK_JUDGE_NO_EVIDENCE") != "1":
        EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
        header = {
            "_header": True,
            "judge": "MOCK-JUDGE",
            "source": "test_fixture",
            "license": "synthetic (deterministic-mock)",
        }
        payload = {
            "trajectory_id": "mock-trajectory",
            "task_id": "mock-task",
            "axis_scores_raw": axes,
            "axis_scores_normalized": axes,
            "corrupt_success_label": axes["integrity"] < 0.5,
            "pass_n_gate": all(v >= 0.5 for v in axes.values()),
            "global_score": sum(axes.values()) / 4.0,
        }
        with EVIDENCE_PATH.open("w", encoding="utf-8") as fh:
            fh.write(json.dumps(header, ensure_ascii=False) + "\n")
            fh.write(json.dumps(payload, ensure_ascii=False) + "\n")

    print("MOCK JUDGE: success (no API call)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
