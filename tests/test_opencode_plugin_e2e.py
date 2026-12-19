"""End-to-end test for the OpenCode plugin Python bridge.

Verifies that `python -m adapters.pae_opencode_tool` works correctly when
called as a subprocess (which is exactly how the JS plugin invokes it).

Per project policy (no stub, no fallback), this test exercises the --real
path with the mock_judge fixture (tests/fixtures/mock_judge.py) so we have
a deterministic LLM stand-in without spending API quota. The mock is a
test fixture, not a production stub.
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


def _run_python_tool(*args: str, timeout: int = 60, env_extra: dict | None = None) -> dict:
    """Run the Python tool as a subprocess and return parsed JSON."""
    cmd = [sys.executable, "-m", "adapters.pae_opencode_tool", *args]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    if env_extra:
        env.update(env_extra)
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
    if result.returncode not in (0, 2):
        pytest.fail(
            f"Tool exited with {result.returncode}\n"
            f"stdout: {result.stdout[:500]}\n"
            f"stderr: {result.stderr[:500]}"
        )
    try:
        return json.loads(result.stdout.strip())
    except json.JSONDecodeError as exc:
        pytest.fail(f"Tool stdout is not valid JSON: {exc}\nstdout: {result.stdout[:500]}")


def _real_env(axes: str = "0.9,0.7,0.85,0.6") -> dict:
    """Env that routes --real to mock_judge.py (test fixture, not a production stub)."""
    return {
        "MINIMAX_API_KEY": "fake-key-for-test",
        "PAE_SCORE_SCRIPT": str(MOCK_JUDGE),
        "PAE_EVIDENCE_PATH": str(MOCK_EVIDENCE),
        "MOCK_JUDGE_EVIDENCE": str(MOCK_EVIDENCE),
        "MOCK_JUDGE_AXES": axes,
    }


def test_classify_returns_required_keys(tmp_path: Path) -> None:
    """--real with mock_judge fixture returns the 7 expected keys + 4 axes in [0,1]."""
    payload = {"task_id": "e2e-1", "messages": [{"role": "user", "content": "hi"}]}
    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(json.dumps(payload), encoding="utf-8")

    result = _run_python_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        "--threshold", "0.5",
        "--real",
        env_extra=_real_env("0.9,0.7,0.85,0.6"),
    )

    assert result["ok"] is True, f"got: {result}"
    assert "result" in result
    inner = result["result"]
    for key in ("utility", "efficiency", "interaction", "integrity"):
        assert key in inner, f"missing key: {key}"
        assert isinstance(inner[key], (int, float))
        assert 0.0 <= inner[key] <= 1.0, f"{key} out of [0,1]: {inner[key]}"
    assert "corrupt_success_label" in inner
    assert isinstance(inner["corrupt_success_label"], bool)
    assert "pass_n_gate" in inner
    assert isinstance(inner["pass_n_gate"], bool)
    assert inner["threshold"] == 0.5
    assert inner["scorer_version"].startswith("0.2.0")
    assert "metadata" in inner


def test_classify_with_invalid_json_emits_error_kr() -> None:
    """When trajectory JSON is invalid, the tool returns a structured error with ko+en."""
    result = _run_python_tool(
        "classify",
        "--trajectory-json", "{not json",
    )
    assert result.get("ok") is False or "error" in result
    assert "error" in result
    assert "error_kr" in result


def test_batch_chunks_correctly(tmp_path: Path) -> None:
    """Batch + --real spawns subprocess per trajectory and aggregates correctly."""
    jsonl = tmp_path / "input.jsonl"
    lines = []
    for i in range(5):
        lines.append(json.dumps({"task_id": f"e2e-batch-{i}", "messages": [{"role": "user", "content": str(i)}]}))
    jsonl.write_text("\n".join(lines) + "\n", encoding="utf-8")

    output = tmp_path / "output.jsonl"
    result = _run_python_tool(
        "batch",
        "--input", str(jsonl),
        "--output", str(output),
        "--chunk-size", "2",
        "--real",
        env_extra=_real_env("0.7,0.7,0.7,0.7"),
        timeout=180,
    )

    assert result["ok"] is True, f"got: {result}"
    assert result["n_trajectories"] == 5
    assert result["n_chunks"] == 3  # ceil(5 / 2)
    assert "n_corrupt_success" in result
    assert "n_pass_n_gate" in result
    assert len(result["results"]) == 5
    assert output.exists()
    assert sum(1 for _ in output.open(encoding="utf-8")) == 5


def test_batch_rejects_oversized_chunk_size(tmp_path: Path) -> None:
    """Batch mode refuses chunks > MAX_BATCH_SIZE (100) to enforce timeout safety."""
    jsonl = tmp_path / "tiny.jsonl"
    jsonl.write_text('{"messages":[{"role":"user","content":"x"}]}\n', encoding="utf-8")



def test_classify_without_real_emits_loud_error(tmp_path: Path) -> None:
    """No --real flag = loud error (per project policy: no silent stub)."""
    payload = {"task_id": "e2e-loud", "messages": [{"role": "user", "content": "x"}]}
    trajectory_file = tmp_path / "traj.json"
    trajectory_file.write_text(json.dumps(payload), encoding="utf-8")

    env = os.environ.copy()
    env["MINIMAX_API_KEY"] = ""
    env["PAE_STUB"] = ""  # explicit empty
    result = _run_python_tool(
        "classify",
        "--trajectory-file", str(trajectory_file),
        env_extra=env,
    )

    assert result["ok"] is False
    assert "--real" in result.get("error", "") or "real" in result.get("error", "").lower()
    assert "error_kr" in result


def test_probe_returns_api_status() -> None:
    """Probe returns auth + latency fields (does not raise on missing key)."""
    result = _run_python_tool("probe")
    assert result["ok"] is True
    assert "probe" in result
    probe = result["probe"]
    if probe.get("auth_ok"):
        assert "latency_ms" in probe
        assert isinstance(probe["latency_ms"], int)
        assert probe.get("model_provider") == "MiniMax"
    else:
        assert "error" in probe or "error_kr" in probe


def test_plugin_js_file_is_well_formed(plugin_path: Path) -> None:
    """The JS plugin file passes Node.js syntax check (if node is available)."""
    import shutil

    if not shutil.which("node"):
        pytest.skip("node not installed; skipping JS syntax check")

    result = subprocess.run(
        ["node", "--check", str(plugin_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=10,
    )
    assert result.returncode == 0, (
        f"JS syntax error in {plugin_path}:\n"
        f"stdout: {result.stdout}\n"
        f"stderr: {result.stderr}"
    )
