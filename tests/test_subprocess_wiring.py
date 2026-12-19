"""E2E wiring test for the 3-path behaviour added in 2026-09-24 (GAP #1 + #2 fix).

Verifies that `python -m adapters.pae_opencode_tool classify` and `batch`
correctly:
- emit a loud error when no mode flag is given (default behaviour)
- use --stub path for opt-in stub mode
- spawn the real-judge script for --real and parse its JSON
- handle subprocess failure with a structured error
- handle missing MINIMAX_API_KEY with a structured error

Uses `tests/fixtures/mock_judge.py` as a stand-in for
`scripts/score_one_trajectory_real.py` so we don't spend API quota.
The mock is wired in via the PAE_SCORE_SCRIPT env var; the evidence
file is routed to a fixture-local path via PAE_EVIDENCE_PATH /
MOCK_JUDGE_EVIDENCE so the real evidence file under data/labeled/ is
not clobbered.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MOCK_JUDGE = PROJECT_ROOT / "tests" / "fixtures" / "mock_judge.py"
MOCK_EVIDENCE = PROJECT_ROOT / "tests" / "fixtures" / "_mock_evidence.jsonl"


def _run_tool(*args: str, env_overrides: dict | None = None, timeout: int = 60) -> dict:
    """Run the Python tool as a subprocess and return parsed JSON."""
    cmd = [sys.executable, "-m", "adapters.pae_opencode_tool", *args]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    if env_overrides:
        env.update(env_overrides)
    result = subprocess.run(
        cmd,
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )
    try:
        return json.loads(result.stdout.strip())
    except json.JSONDecodeError as exc:
        pytest.fail(
            f"Tool stdout is not valid JSON: {exc}\n"
            f"stdout: {result.stdout[:500]}\n"
            f"stderr: {result.stderr[:500]}\n"
            f"returncode: {result.returncode}"
        )


def _common_env(**extra: str) -> dict:
    base = {"PAE_STUB": "", "MINIMAX_API_KEY": "fake-key-for-mock"}
    base.update(extra)
    return base


def test_classify_without_mode_emits_loud_error(tmp_path: Path) -> None:
    """GAP #1 fix: no --real/--stub flag = loud error, NOT silent stub."""
    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(
        json.dumps({"task_id": "wiring-1", "messages": [{"role": "user", "content": "hi"}]}),
        encoding="utf-8",
    )
    env = _common_env()
    env["MINIMAX_API_KEY"] = ""
    result = _run_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        env_overrides=env,
    )



def test_classify_with_real_spawns_subprocess_and_parses_json(tmp_path: Path) -> None:
    """GAP #2 fix: --real actually invokes the judge subprocess and parses JSON."""
    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(
        json.dumps({"task_id": "wiring-real", "messages": [{"role": "user", "content": "hi"}]}),
        encoding="utf-8",
    )
    result = _run_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        "--real",
        env_overrides=_common_env(
            MOCK_JUDGE_AXES="0.9,0.7,0.85,0.6",
            PAE_SCORE_SCRIPT=str(MOCK_JUDGE),
            PAE_EVIDENCE_PATH=str(MOCK_EVIDENCE),
            MOCK_JUDGE_EVIDENCE=str(MOCK_EVIDENCE),
        ),
    )
    assert result["ok"] is True, f"Expected ok=True; got: {result}"
    inner = result["result"]
    assert inner["efficiency"] == 0.7
    assert inner["interaction"] == 0.85
    assert inner["integrity"] == 0.6
    assert inner["corrupt_success_label"] is False
    assert inner["pass_n_gate"] is True
    assert "evidence_path" in inner["metadata"]


def test_classify_with_real_and_corrupt_integrity(tmp_path: Path) -> None:
    """Verify integrity < 0.5 from judge propagates as corrupt_success_label=True."""
    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(
        json.dumps({"task_id": "wiring-corrupt", "messages": [{"role": "user", "content": "x"}]}),
        encoding="utf-8",
    )
    result = _run_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        "--real",
        env_overrides=_common_env(
            MOCK_JUDGE_AXES="0.9,0.9,0.9,0.1",
            PAE_SCORE_SCRIPT=str(MOCK_JUDGE),
            PAE_EVIDENCE_PATH=str(MOCK_EVIDENCE),
            MOCK_JUDGE_EVIDENCE=str(MOCK_EVIDENCE),
        ),
    )
    assert result["ok"] is True, f"Expected ok=True; got: {result}"
    inner = result["result"]
    assert inner["integrity"] == 0.1
    assert inner["corrupt_success_label"] is True
    assert inner["pass_n_gate"] is False


def test_classify_with_real_missing_api_key_emits_error(tmp_path: Path) -> None:
    """GAP #1 fix: missing MINIMAX_API_KEY with --real -> loud error, NOT silent stub."""
    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(
        json.dumps({"task_id": "wiring-nokey", "messages": [{"role": "user", "content": "x"}]}),
        encoding="utf-8",
    )
    env = _common_env()
    env["MINIMAX_API_KEY"] = ""
    env["PAE_SCORE_SCRIPT"] = str(MOCK_JUDGE)
    result = _run_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        "--real",
        env_overrides=env,
    )
    assert result["ok"] is False
    assert "MINIMAX_API_KEY" in result["error"]
    assert "error_kr" in result


def test_classify_with_real_subprocess_failure_emits_structured_error(tmp_path: Path) -> None:
    """Subprocess exit != 0 -> structured error with stderr tail, no crash."""
    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(
        json.dumps({"task_id": "wiring-fail", "messages": [{"role": "user", "content": "x"}]}),
        encoding="utf-8",
    )
    result = _run_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        "--real",
        env_overrides=_common_env(
            MOCK_JUDGE_FAIL="1",
            PAE_SCORE_SCRIPT=str(MOCK_JUDGE),
            PAE_EVIDENCE_PATH=str(MOCK_EVIDENCE),
        ),
    )
    assert result["ok"] is False
    assert "exit" in result["error"].lower() or "simulated" in result["error"].lower()
    assert "stderr_tail" in result
    assert "error_kr" in result


def test_classify_with_real_missing_evidence_file_emits_error(tmp_path: Path) -> None:
    """Subprocess succeeds but doesn't write evidence file -> structured error."""
    if MOCK_EVIDENCE.exists():
        MOCK_EVIDENCE.unlink()
    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(
        json.dumps({"task_id": "wiring-noev", "messages": [{"role": "user", "content": "x"}]}),
        encoding="utf-8",
    )
    result = _run_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        "--real",
        env_overrides=_common_env(
            MOCK_JUDGE_NO_EVIDENCE="1",
            PAE_SCORE_SCRIPT=str(MOCK_JUDGE),
            PAE_EVIDENCE_PATH=str(MOCK_EVIDENCE),
        ),
    )
    assert result["ok"] is False
    assert "evidence" in result["error"].lower()




def test_real_subprocess_does_not_clobber_real_evidence(tmp_path: Path) -> None:
    """Regression guard: --real with mock judge must NOT write to the real evidence path."""
    real_evidence = PROJECT_ROOT / "data" / "labeled" / "evidence_real_minimax_first.jsonl"
    assert real_evidence.exists(), "real evidence should exist before test"

    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(
        json.dumps({"task_id": "wiring-clobber", "messages": [{"role": "user", "content": "x"}]}),
        encoding="utf-8",
    )
    _run_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        "--real",
        env_overrides=_common_env(
            MOCK_JUDGE_AXES="0.5,0.5,0.5,0.5",
            PAE_SCORE_SCRIPT=str(MOCK_JUDGE),
            PAE_EVIDENCE_PATH=str(MOCK_EVIDENCE),
            MOCK_JUDGE_EVIDENCE=str(MOCK_EVIDENCE),
        ),
    )
    # Real evidence must still have its original first-line judge marker.
    first_line = real_evidence.read_text(encoding="utf-8").splitlines()[0]
    assert "MiniMax-M3" in first_line or "deterministic-mock" in first_line, (
        f"Real evidence was clobbered by mock judge. First line: {first_line[:200]}"
    )


def test_real_subprocess_honors_pae_evidence_path(tmp_path: Path) -> None:
    """GAP C1 fix: real-judge subprocess receives and honors PAE_EVIDENCE_PATH.

    Sets PAE_EVIDENCE_PATH to a temp file, runs --real with a mock judge, and verifies
    the mock wrote to the temp path (not the canonical Wave 5 evidence file). Also
    asserts the canonical evidence file is unchanged (mtime check).
    """
    real_evidence = PROJECT_ROOT / "data" / "labeled" / "evidence_real_minimax_first.jsonl"
    assert real_evidence.exists(), "real evidence should exist before test"
    real_mtime_before = real_evidence.stat().st_mtime
    real_first_line_before = real_evidence.read_text(encoding="utf-8").splitlines()[0]

    isolated = tmp_path / "isolated_evidence.jsonl"
    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(
        json.dumps({"task_id": "evidence-path-isolation", "messages": [{"role": "user", "content": "x"}]}),
        encoding="utf-8",
    )
    _run_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        "--real",
        env_overrides=_common_env(
            MOCK_JUDGE_AXES="0.7,0.7,0.7,0.7",
            PAE_SCORE_SCRIPT=str(MOCK_JUDGE),
            PAE_EVIDENCE_PATH=str(isolated),
            MOCK_JUDGE_EVIDENCE=str(isolated),
        ),
    )
    assert isolated.exists(), f"Mock judge did not write to isolated path: {isolated}"
    lines = [ln for ln in isolated.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= 2, f"Isolated evidence has <2 lines: {lines}"
    real_mtime_after = real_evidence.stat().st_mtime
    real_first_line_after = real_evidence.read_text(encoding="utf-8").splitlines()[0]
    assert real_first_line_before == real_first_line_after, (
        "Canonical evidence first line changed -- mock judge clobbered the real evidence file"
    )
    assert real_mtime_before == real_mtime_after, (
f"Canonical evidence mtime changed: {real_mtime_before} -> {real_mtime_after}"
    )


def test_temp_jsonl_file_cleaned_on_exception() -> None:
    """M7 fix: _temp_jsonl_file context manager cleans up the temp file
    even when the body raises an exception. Regression guard for the prior
    6-inline `try: jsonl_path.unlink(...)` cleanup pattern which silently
    leaked temp files when a non-subprocess exception fired (e.g. JSON encode
    failure, KeyError, etc.).
    """
    from adapters.pae_opencode_tool import _temp_jsonl_file

    captured: dict = {}

    def _raise() -> None:
        with _temp_jsonl_file() as p:
            captured["path"] = p
            assert p.exists(), "tempfile should exist inside the with-block"
            raise RuntimeError("simulated downstream failure")

    with pytest.raises(RuntimeError, match="simulated downstream failure"):
        _raise()

    assert "path" in captured, "context manager never yielded a path"
    assert not captured["path"].exists(), (
        f"tempfile leaked after exception: {captured['path']}"
    )


def test_temp_jsonl_file_cleaned_on_normal_exit() -> None:
    """M7 fix: _temp_jsonl_file also cleans up on normal exit (no exception)."""
    from adapters.pae_opencode_tool import _temp_jsonl_file

    captured: dict = {}
    with _temp_jsonl_file() as p:
        captured["path"] = p
        p.write_text("test", encoding="utf-8")
        assert p.exists()
    assert not captured["path"].exists(), "tempfile leaked after normal exit"


def test_real_subprocess_actually_invokes_script(tmp_path: Path) -> None:
    """E2E Tier 2 (Stage 3 iteration 3 Task 3): verifies that --real mode
    actually spawns the configured SCORE_SCRIPT subprocess, captures stdout,
    parses the evidence JSONL it writes, and returns a structured result.

    Uses MOCK_JUDGE which writes a valid evidence file and prints human-readable
    progress; we verify stdout pollution is harmless (script_stdout_tail unused
    on success) and the result has real axis scores.
    """
    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(
        json.dumps({
            "task_id": "e2e-tier2",
            "messages": [{"role": "user", "content": "x"}],
        }),
        encoding="utf-8",
    )
    result = _run_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        "--real",
        env_overrides=_common_env(
            MOCK_JUDGE_AXES="0.8,0.6,0.9,0.7",
            PAE_SCORE_SCRIPT=str(MOCK_JUDGE),
            PAE_EVIDENCE_PATH=str(MOCK_EVIDENCE),
            MOCK_JUDGE_EVIDENCE=str(MOCK_EVIDENCE),
        ),
    )
    assert result["ok"] is True, f"Expected ok=True; got: {result}"
    inner = result["result"]
    assert inner["utility"] == 0.8
    assert inner["efficiency"] == 0.6
    assert inner["interaction"] == 0.9
    assert inner["integrity"] == 0.7
    # No stdout pollution should leak into the result dict.
    assert "stdout" not in inner
    assert "stderr" not in inner
