"""Isolated process-contract tests for ``automation/start_monthly_run.ps1``.

Each test copies the wrapper into a temporary project tree and puts a stub
``opencode`` first on ``PATH``, so no real agent, task or project file is touched.
"""

from __future__ import annotations

import codecs
import datetime as dt
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_SOURCE = ROOT / "automation" / "start_monthly_run.ps1"
PWSH = shutil.which("pwsh")
RUN_DATE = "2026-12-21"
DEFAULT_MODEL = "opencode/gpt-6-luna"

pytestmark = pytest.mark.skipif(PWSH is None, reason="pwsh is not available")


def _make_stub(bin_dir: Path, exit_code: int) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        stub = bin_dir / "opencode.cmd"
        stub.write_bytes(f"@echo off\r\necho opencode-stub\r\nexit /b {exit_code}\r\n".encode("ascii"))
        return
    stub = bin_dir / "opencode"
    stub.write_bytes(f"#!/bin/sh\necho opencode-stub\nexit {exit_code}\n".encode("ascii"))
    stub.chmod(0o755)


def _prepare_project(tmp_path: Path, exit_code: int) -> tuple[Path, Path]:
    automation_dir = tmp_path / "automation"
    automation_dir.mkdir(parents=True)
    script = automation_dir / "start_monthly_run.ps1"
    shutil.copyfile(SCRIPT_SOURCE, script)
    prompt = "Test prompt.\n"
    (automation_dir / "monthly-prompt.md").write_text(prompt, encoding="utf-8")
    if os.name != "nt":
        # pwsh on POSIX may treat the backslash in the script prompt path literally.
        (tmp_path / "automation\\monthly-prompt.md").write_text(prompt, encoding="utf-8")
    bin_dir = tmp_path / "bin"
    _make_stub(bin_dir, exit_code)
    return script, bin_dir


def _run_wrapper(
    tmp_path: Path, *, exit_code: int, model: str | None = "test/model", catch_up: bool = False
) -> subprocess.CompletedProcess[str]:
    pwsh = PWSH
    assert pwsh is not None  # guarded by the module-level skipif
    script, bin_dir = _prepare_project(tmp_path, exit_code)
    env = os.environ.copy()
    env.pop("MONTHLY_RUN_MODEL", None)
    path_key = next((key for key in env if key.upper() == "PATH"), "PATH")
    existing_path = env.get(path_key, "")
    env[path_key] = str(bin_dir) + (os.pathsep + existing_path if existing_path else "")
    command = [pwsh, "-NoProfile", "-File", str(script), "-RunDate", RUN_DATE]
    if model is not None:
        command += ["-Model", model]
    if catch_up:
        command.append("-CatchUp")
    return subprocess.run(  # noqa: S603
        command,
        capture_output=True,
        check=False,
        cwd=tmp_path,
        encoding="utf-8",
        env=env,
        errors="replace",
        text=True,
        timeout=120,
    )


def _load_record(tmp_path: Path) -> tuple[Path, dict[str, Any]]:
    # Locate by name: the script hardcodes backslash separators, which pwsh on
    # POSIX may keep literal instead of treating them as path separators.
    candidates = sorted(tmp_path.rglob(f"{RUN_DATE}.json"))
    assert len(candidates) == 1, f"expected exactly one run record, found: {candidates}"
    record_path = candidates[0]
    raw = record_path.read_bytes()
    assert not raw.startswith(codecs.BOM_UTF8), "record JSON must be BOM-free"
    record = json.loads(raw.decode("utf-8"))
    assert isinstance(record, dict)
    return record_path, record


def _find_log(tmp_path: Path) -> Path:
    candidates = sorted(tmp_path.rglob(f"{RUN_DATE}.log"))
    assert len(candidates) == 1, f"expected exactly one run log, found: {candidates}"
    return candidates[0]


def _parse_iso(value: Any) -> dt.datetime:
    assert isinstance(value, str)
    text = value.strip()
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    # The .NET round-trip format can carry 7 fractional digits; Python parses microseconds reliably.
    text = re.sub(r"\.(\d{6})\d+", r".\1", text)
    return dt.datetime.fromisoformat(text)


def test_success_exit_zero_writes_completed_record(tmp_path: Path) -> None:
    result = _run_wrapper(tmp_path, exit_code=0)

    assert result.returncode == 0, result.stdout + result.stderr
    record_path, record = _load_record(tmp_path)
    assert record_path.name == f"{RUN_DATE}.json"
    assert record["run_date"] == RUN_DATE
    assert isinstance(record["run_id"], str)
    assert record["run_id"].startswith(f"{RUN_DATE}-")
    _parse_iso(record["started_at"])
    _parse_iso(record["finished_at"])
    assert record["model"] == "test/model"
    assert record["catch_up"] is False
    assert record["status"] == "completed"
    assert record["status_scope"] == "process_exit"
    assert record["exit_code"] == 0
    assert record["log"] == f"review\\monthly-runs\\{RUN_DATE}.log"
    assert _find_log(tmp_path).is_file()


def test_failure_exit_seven_writes_failed_record(tmp_path: Path) -> None:
    result = _run_wrapper(tmp_path, exit_code=7)

    assert result.returncode == 7, result.stdout + result.stderr
    _, record = _load_record(tmp_path)
    assert record["run_date"] == RUN_DATE
    assert record["status"] == "failed"
    assert record["status_scope"] == "process_exit"
    assert record["exit_code"] == 7
    assert _find_log(tmp_path).is_file()


def test_catch_up_sets_catch_up_flag_in_record(tmp_path: Path) -> None:
    result = _run_wrapper(tmp_path, exit_code=0, catch_up=True)

    assert result.returncode == 0, result.stdout + result.stderr
    _, record = _load_record(tmp_path)
    assert record["catch_up"] is True
    assert record["status"] == "completed"


def test_default_model_is_used_without_model_argument(tmp_path: Path) -> None:
    result = _run_wrapper(tmp_path, exit_code=0, model=None)

    assert result.returncode == 0, result.stdout + result.stderr
    _, record = _load_record(tmp_path)
    assert record["model"] == DEFAULT_MODEL
