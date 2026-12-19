"""
Conftest for W2-T2 characterization tests.

The project root is added to sys.path by pyproject.toml's
[tool.pytest.ini_options].pythonpath = ["."] setting (Wave 7).
This conftest only documents the layout and provides fixtures
for the e2e tests.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Belt-and-suspenders: if someone runs pytest without the
# pyproject.toml pythonpath (e.g. older pytest versions), keep the
# project root on sys.path so the test suite can import the
# adapters/adarubric_integration packages directly. This is NOT a
# production fallback - it is a test-only path bootstrap.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

# E2E fixtures for Wave 7 OpenCode plugin tests.
import pytest


@pytest.fixture(autouse=True)
def _ensure_utf8_env():
    """Force PYTHONIOENCODING=utf-8 + PYTHONUTF8=1 for every test.
    autouse=True means every test inherits this. We set os.environ
    directly (not monkeypatch) so subprocess.run(env=os.environ.copy())
    inherits the UTF-8 encoding in child processes.
    Without this, Korean Windows cp949 environments fail to decode stdout
    in e2e subprocess tests (2 of 60 tests fail).
    """
    saved_io, saved_utf8 = os.environ.get("PYTHONIOENCODING"), os.environ.get("PYTHONUTF8")
    os.environ["PYTHONIOENCODING"] = "utf-8"
    os.environ["PYTHONUTF8"] = "1"
    yield
    if saved_io is None:
        os.environ.pop("PYTHONIOENCODING", None)
    else:
        os.environ["PYTHONIOENCODING"] = saved_io
    if saved_utf8 is None:
        os.environ.pop("PYTHONUTF8", None)
    else:
        os.environ["PYTHONUTF8"] = saved_utf8


@pytest.fixture
def project_root() -> Path:
    return _PROJECT_ROOT


@pytest.fixture
def plugin_path(project_root: Path) -> Path:
    return project_root / ".opencode" / "plugins" / "corrupt-success.js"


@pytest.fixture
def sample_trajectory_dict() -> dict:
    """Minimal trajectory payload the JS plugin can forward."""
    return {
        "task_id": "test-task-001",
        "messages": [
            {"role": "system", "content": "You are a helpful airline agent."},
            {"role": "user", "content": "I want to cancel my reservation."},
            {"role": "assistant", "content": "Sure, what is your confirmation number?"},
        ],
    }
