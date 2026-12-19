"""OpenCode tool entry point for PAE 4-axis classifier.

This module is invoked by `.opencode/plugins/corrupt-success.js` via:
    spawnSync("python", ["-m", "adapters.pae_opencode_tool", ...])

It accepts a trajectory (JSON dict, list of messages, or file path) and
returns the PAE 4-axis classification as JSON on stdout (single line,
no progress noise). Errors are emitted as JSON {"ok": false, "error": ...}
so the JS plugin can surface them to the LLM cleanly.

Single mode: --real only (MINIMAX_API_KEY required). No stub fallback exists by project policy.
- Single trajectory: --trajectory-json <json> or --trajectory-file <path>
- Batch: --input <jsonl> --output <jsonl> --chunk-size N (default 20, max 100)
- Probe: --probe (MiniMax API status check)

Behaviour (single mode, 2026-09-24):
- (no flag)        -> LOUD ERROR. Asks user to pass --real.
- --real           -> Subprocess-spawn `scripts/score_one_trajectory_real.py`
                       and parse its JSON. Requires MINIMAX_API_KEY env var.
                       Per-trajectory ~3s. For --real on batch, see note below.

Env:
- MINIMAX_API_KEY (required for --real; loud error if missing)
- PAE_OUTPUT=json (default, single-line JSON stdout)
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from pathlib import Path
from typing import Any

# Constants
MAX_BATCH_SIZE = 100  # Hard cap — OpenCode 5min timeout safety margin
DEFAULT_CHUNK_SIZE = 20
DEFAULT_THRESHOLD = 0.5
REAL_SUBPROCESS_TIMEOUT_SECONDS = 60  # per-trajectory; plugin timeout is 300s
PROJECT_ROOT = Path(__file__).resolve().parent.parent
# PAE_SCORE_SCRIPT env var allows tests to override the real-judge script path
# (e.g. to a mock that doesn't spend API quota). Defaults to the bundled script.
SCORE_SCRIPT = Path(os.environ.get("PAE_SCORE_SCRIPT", str(
PROJECT_ROOT / "scripts" / "score_one_trajectory_real.py"
)))


@contextmanager
def _temp_jsonl_file():
    """Yield a unique temp JSONL path; auto-cleanup on exit (incl. exceptions).

    Replaces the 6 inline `try: jsonl_path.unlink(...) except OSError: pass` blocks.
    Safe for concurrent plugin calls (mkstemp gives a unique path per call).
    """
    fd, path_str = tempfile.mkstemp(
        prefix="pae_plugin_real_input_",
        suffix=".jsonl",
        dir=str(PROJECT_ROOT / "data" / "labeled"),
    )
    # Close the fd immediately on Windows so unlink() doesn't fail with
    # WinError 32 ("file in use"). POSIX allows unlink-while-open; Windows does not.
    os.close(fd)
    path = Path(path_str)
    try:
        yield path
    finally:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass


def _emit(payload: dict[str, Any]) -> None:
    """Single-line JSON to stdout (LLM-friendly)."""
    print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))


def _emit_error(message: str, korean: str | None = None, **extra: Any) -> None:
    """Emit error JSON with Korean + English message."""
    payload = {
        "ok": False,
        "error": message,
        "error_kr": korean or "",
    }
    payload.update(extra)
    _emit(payload)


def _run_real_judge_subprocess(
    trajectory: Any,
    threshold: float,
) -> dict[str, Any]:
    """Spawn `scripts/score_one_trajectory_real.py` and parse its JSON output.

    GAP #2 fix: the plugin now actually invokes the real-judge script instead
    of silently falling back to placeholder 0.5. Returns a tool-result dict on
    success, or a structured error dict on failure (subprocess, parse, key).
    """
    api_key = os.environ.get("MINIMAX_API_KEY")
    if not api_key:
        return {
            "ok": False,
            "error": (
                "MINIMAX_API_KEY env var not set. --real requires the API key. "
                "Run `export MINIMAX_API_KEY=<your-key>` (POSIX) or "
                "`$env:MINIMAX_API_KEY='<your-key>'` (PowerShell) and retry."
            ),
            "error_kr": (
                "환경변수 MINIMAX_API_KEY 가 설정되지 않았습니다. "
                "--real 모드는 API key 가 필수입니다. "
                "환경변수 설정 후 재시도하세요."
            ),
        }

    if not SCORE_SCRIPT.exists():
        return {
            "ok": False,
            "error": f"Real judge script not found at {SCORE_SCRIPT}",
            "error_kr": f"실제 judge 스크립트를 찾을 수 없습니다: {SCORE_SCRIPT}",
        }

    # Build the JSONL line the script expects (1 trajectory = 1 line + header).
    # The script reads --line N where line 1 is header, line 2 is trajectory.
    traj_record = {
        "trajectory_id": trajectory.get("trajectory_id", "plugin-trajectory")
        if isinstance(trajectory, dict)
        else "plugin-trajectory",
        "task_id": trajectory.get("task_id", "plugin-task")
        if isinstance(trajectory, dict)
        else "plugin-task",
        "messages": trajectory.get("messages", trajectory)
        if isinstance(trajectory, dict)
        else trajectory,
    }
    header_record = {
        "_header": True,
        "judge": "MiniMax-M3 via https://api.minimax.io/v1/chat/completions",
        "source": "opencode-plugin",
        "license": "synthetic (deterministic-mock) — generated by plugin path",
    }
    # Use a context-managed tempfile to avoid concurrent plugin calls racing on a
    # fixed path AND guarantee cleanup on every exit path (success, exception, return).
    # Previously this wrote to data/labeled/_plugin_real_input.jsonl (TOCTOU under
    # parallel calls). mkstemp gives a unique path per call; the context manager
    # replaces 6 inline `try: jsonl_path.unlink(...) except OSError: pass` blocks.
    with _temp_jsonl_file() as jsonl_path:
        with jsonl_path.open("w", encoding="utf-8") as fh:
            fh.write(
                json.dumps(header_record, ensure_ascii=False) + "\n"
                + json.dumps(traj_record, ensure_ascii=False) + "\n"
            )

        # Resolve the evidence path the same way as the local read below, so we can
        # propagate it to the subprocess via PAE_EVIDENCE_PATH. Without this propagation,
        # the subprocess would clobber the canonical Wave 5 evidence file even when the
        # caller (test or shell script) routed output elsewhere.
        _default_evidence = PROJECT_ROOT / "data" / "labeled" / "evidence_real_minimax_first.jsonl"
        evidence_path = Path(os.environ.get("PAE_EVIDENCE_PATH", str(_default_evidence)))
        # Spawn the script. We capture stdout -- the script prints sectioned
        # human-readable output; we extract the evidence JSONL it writes.
        try:
            completed = subprocess.run(
                [sys.executable, str(SCORE_SCRIPT), "--input", str(jsonl_path), "--line", "2"],
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=REAL_SUBPROCESS_TIMEOUT_SECONDS,
                env={
                    **os.environ,
                    "PYTHONIOENCODING": "utf-8",
                    "PYTHONUTF8": "1",
                    "PAE_EVIDENCE_PATH": str(evidence_path),
                },
            )
        except subprocess.TimeoutExpired as exc:
            return {
                "ok": False,
                "error": (
                    f"Real judge script timed out after {REAL_SUBPROCESS_TIMEOUT_SECONDS}s. "
                    f"Retry with a smaller trajectory or check MiniMax API status. "
                    f"Original: {exc}"
                ),
                "error_kr": (
                    f"실제 judge 스크립트가 {REAL_SUBPROCESS_TIMEOUT_SECONDS}초 후 timeout. "
                    "trajectory 를 줄이거나 API 상태를 확인 후 재시도하세요."
                ),
                "stderr_tail": (exc.stderr or b"")[-500:].decode("utf-8", errors="replace")
                if isinstance(exc.stderr, bytes)
                else (exc.stderr or "")[-500:],
            }

        if completed.returncode != 0:
            return {
                "ok": False,
                "error": (
                    f"Real judge script exited with code {completed.returncode}. "
                    f"stderr tail: {(completed.stderr or '')[-500:]}"
                ),
                "error_kr": (
                    f"실제 judge 스크립트 종료 코드 {completed.returncode}. "
                    "MiniMax API 상태와 MINIMAX_API_KEY 를 확인하세요."
                ),
                "stderr_tail": (completed.stderr or "")[-500:],
            }

        if not evidence_path.exists():
            return {
                "ok": False,
                "error": (
                    f"Real judge script succeeded but evidence file missing: {evidence_path}. "
                    "Check script output for clues."
                ),
                "error_kr": (
                    f"실제 judge 스크립트는 성공했지만 evidence 파일이 없습니다: {evidence_path}. "
                    "스크립트 출력을 확인하세요."
                ),
                "script_stdout_tail": completed.stdout[-500:],
            }

        try:
            lines = [
                ln for ln in evidence_path.read_text(encoding="utf-8").splitlines() if ln.strip()
            ]
            payload_line = json.loads(lines[1])  # line 1 is header
        except (IndexError, json.JSONDecodeError) as exc:
            return {
                "ok": False,
                "error": (
                    f"Failed to parse real-judge evidence JSONL: {exc}. "
                    f"Evidence file: {evidence_path}"
                ),
                "error_kr": (
                    f"실제 judge 결과 JSONL 파싱 실패: {exc}. "
                    f"evidence 파일: {evidence_path}"
                ),
            }

        axis_scores_normalized = payload_line.get("axis_scores_normalized") or {}
        if not all(k in axis_scores_normalized for k in ("utility", "efficiency",
                                                         "interaction", "integrity")):
            return {
                "ok": False,
                "error": (
                    f"Real judge payload missing axis scores. "
                    f"Keys: {sorted(axis_scores_normalized.keys())}"
                ),
                "error_kr": (
                    f"실제 judge 결과에 axis 점수가 없습니다. "
                    f"키: {sorted(axis_scores_normalized.keys())}"
                ),
            }

        corrupt_success = bool(payload_line.get("corrupt_success_label"))
        pass_n = bool(payload_line.get("pass_n_gate"))

        return {
            "ok": True,
            "result": {
                "utility": axis_scores_normalized["utility"],
                "efficiency": axis_scores_normalized["efficiency"],
                "interaction": axis_scores_normalized["interaction"],
                "integrity": axis_scores_normalized["integrity"],
                "corrupt_success_label": corrupt_success,
                "pass_n_gate": pass_n,
                "threshold": threshold,
                "scorer_version": "0.2.0-real-spawn",
                "metadata": {
                    "mode": "real",
                    "last_error": None,
                    "judge": "MiniMax-M3",
                    "subprocess_script": str(SCORE_SCRIPT.relative_to(PROJECT_ROOT)),
                    "global_score_raw": payload_line.get("global_score"),
                    "evidence_path": str(evidence_path.relative_to(PROJECT_ROOT)),
                },
            },
        }




def cmd_classify(args: argparse.Namespace) -> int:
    """Single-trajectory classification. real flag required (single mode, no fallback)."""

    if not getattr(args, "real", False):
        _emit_error(
            "--real 플래그가 필요합니다. MINIMAX_API_KEY env var 설정 후 --real 을 명시하세요.",
            "[KR] --real 플래그가 필요합니다. MINIMAX_API_KEY env var 설정 후 --real 을 명시하세요. "
            "[EN] --real flag is required. Set MINIMAX_API_KEY env var and pass --real. "
            "See `python -m adapters.pae_opencode_tool classify --help`.",
        )
        return 2

    if args.trajectory_json:
        try:
            trajectory = json.loads(args.trajectory_json)
        except json.JSONDecodeError as exc:
            _emit_error(
                f"Invalid JSON in --trajectory-json: {exc}",
                "JSON 파싱 실패. --trajectory-file 사용을 권장합니다.",
            )
            return 2
    elif args.trajectory_file:
        path = Path(args.trajectory_file)
        if not path.exists():
            _emit_error(
                f"--trajectory-file not found: {path}",
                f"파일이 없습니다: {path}",
            )
            return 2
        try:
            trajectory = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            _emit_error(
                f"Invalid JSON in {path}: {exc}",
                f"{path} 의 JSON 이 잘못되었습니다.",
            )
            return 2
    else:
        _emit_error(
            "Provide --trajectory-json or --trajectory-file",
            "--trajectory-json 또는 --trajectory-file 인자 필요",
        )
        return 2

    payload = _run_real_judge_subprocess(trajectory, threshold=args.threshold)
    _emit(payload)
    return 0 if payload.get("ok") else 2

def cmd_batch(args: argparse.Namespace) -> int:
    """Batch classification with chunking. real flag required (single mode, no fallback). Note: 180 trajectories real judge spawns ~9 minutes wall-clock.
    """
    if not getattr(args, "real", False):
        _emit_error(
            "--real 플래그가 필요합니다. MINIMAX_API_KEY env var 설정 후 --real 을 명시하세요. (batch)",
            "[KR] --real 플래그가 필요합니다. MINIMAX_API_KEY env var 설정 후 --real 을 명시하세요. (batch) "
            "[EN] --real flag is required. Set MINIMAX_API_KEY env var and pass --real. (batch) "
            "See `python -m adapters.pae_opencode_tool batch --help`.",
        )
        return 2

    chunk_size = min(args.chunk_size, MAX_BATCH_SIZE)
    if args.chunk_size > MAX_BATCH_SIZE:
        _emit_error(
            f"--chunk-size {args.chunk_size} exceeds hard cap {MAX_BATCH_SIZE}. "
            f"OpenCode 5min timeout safety margin.",
            f"--chunk-size {args.chunk_size} 은 상한 {MAX_BATCH_SIZE} 을 초과합니다. "
            f"OpenCode 5분 timeout 안전 마진 때문입니다.",
        )
        return 2

    input_path = Path(args.input)
    if not input_path.exists():
        _emit_error(f"--input not found: {input_path}", f"입력 파일 없음: {input_path}")
        return 1

    output_path = Path(args.output) if args.output else None
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    trajectories: list[dict] = []
    with input_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                trajectories.append(json.loads(line))
            except json.JSONDecodeError as exc:
                _emit_error(f"Invalid JSONL on line {len(trajectories)+1}: {exc}",
                            f"{len(trajectories)+1}행 JSON 파싱 실패")
                return 2

    results = []
    n_corrupt = 0
    n_pass = 0
    sum_axes = {"utility": 0.0, "efficiency": 0.0, "interaction": 0.0, "integrity": 0.0}

    for i, traj in enumerate(trajectories):
        chunk_idx = i // chunk_size
        in_chunk_idx = i % chunk_size
        payload = _run_real_judge_subprocess(traj, threshold=args.threshold)
        if not payload.get("ok"):
            _emit_error(f"Trajectory {i} failed: {payload.get('error')}",
                        f"{i}번째 trajectory 실패")
            return 2
        result = payload["result"]
        result["_chunk"] = chunk_idx
        result["_in_chunk_idx"] = in_chunk_idx
        results.append(result)
        if result["corrupt_success_label"]:
            n_corrupt += 1
        if result["pass_n_gate"]:
            n_pass += 1
        for k in sum_axes:
            sum_axes[k] += result[k]

    n = len(trajectories)
    avg_axes = {k: round(v / n, 4) if n else 0.0 for k, v in sum_axes.items()}

    summary = {
        "ok": True,
        "threshold": args.threshold,
        "chunk_size": chunk_size,
        "n_trajectories": n,
        "n_chunks": (n + chunk_size - 1) // chunk_size,
        "n_corrupt_success": n_corrupt,
        "n_pass_n_gate": n_pass,
        "avg_axes": avg_axes,
        "results": results,
    }

    if output_path:
        with output_path.open("w", encoding="utf-8") as f:
            for r in results:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    _emit(summary)


def cmd_probe(args: argparse.Namespace) -> int:
    """MiniMax API status check.
    """
    import urllib.request

    api_key = os.environ.get("MINIMAX_API_KEY", "")
    if not api_key:
        _emit({
            "ok": True,
            "probe": {
                "auth_ok": False,
                "latency_ms": None,
                "error": "MINIMAX_API_KEY env var not set",
                "error_kr": "환경변수 MINIMAX_API_KEY 미설정",
            },
        })
        return 0

    try:
        import time
        req = urllib.request.Request(
            "https://api.minimax.io/v1/models",
            headers={"Authorization": f"Bearer {api_key}"},
        )
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=5) as resp:
            latency_ms = int((time.time() - t0) * 1000)
            _emit({
                "ok": True,
                "probe": {
                    "auth_ok": resp.status == 200,
                    "latency_ms": latency_ms,
                    "status_code": resp.status,
                    "model_provider": "MiniMax",
                    "model": "MiniMax-M3",
                },
            })
            return 0
    except Exception as exc:
        _emit({
            "ok": True,
            "probe": {
                "auth_ok": False,
                "latency_ms": None,
                "error": f"{type(exc).__name__}: {exc}",
                "error_kr": f"API 호출 실패: {type(exc).__name__}",
            },
        })
        return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pae-opencode-tool",
        description="PAE 4-axis classifier — OpenCode plugin entry point",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # classify
    p_cls = sub.add_parser("classify", help="Classify a single trajectory")
    p_cls.add_argument("--trajectory-json", help="JSON string of trajectory")
    p_cls.add_argument("--trajectory-file", help="Path to JSON file with trajectory")
    p_cls.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    p_cls.add_argument("--real", action="store_true",
                       help="Spawn scripts/score_one_trajectory_real.py to call real "
                            "MiniMax judge (requires MINIMAX_API_KEY). Per-trajectory ~3s.")

    p_cls.set_defaults(func=cmd_classify)

    # batch
    p_bat = sub.add_parser("batch", help="Classify a batch of trajectories (JSONL)")
    p_bat.add_argument("--input", required=True, help="Input JSONL path")
    p_bat.add_argument("--output", help="Output JSONL path (optional)")
    p_bat.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE,
                       help=f"Chunk size (default {DEFAULT_CHUNK_SIZE}, max {MAX_BATCH_SIZE})")
    p_bat.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    p_bat.add_argument("--real", action="store_true",
                       help="Spawn real MiniMax judge subprocess per trajectory. "
                            "SLOW: ~9min for 180 trajectories.")

    p_bat.set_defaults(func=cmd_batch)

    # probe
    p_prb = sub.add_parser("probe", help="Probe MiniMax API status")
    p_prb.set_defaults(func=cmd_probe)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        _emit_error(
            f"Unhandled exception: {type(exc).__name__}: {exc}",
            f"예기치 않은 오류: {type(exc).__name__}: {exc}",
        )
        return 3


if __name__ == "__main__":
    sys.exit(main())
