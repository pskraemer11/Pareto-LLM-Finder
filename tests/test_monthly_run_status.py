"""Offline tests for the harness-neutral monthly run status checker."""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import check_monthly_run_status as status  # noqa: E402


def test_read_records_finds_only_the_requested_month(tmp_path: Path, monkeypatch: object) -> None:
    run_dir = tmp_path / "monthly-runs"
    run_dir.mkdir()
    (run_dir / "2026-12-01.json").write_text('{"status": "completed"}', encoding="utf-8")
    (run_dir / "2026-11-01.json").write_text('{"status": "failed"}', encoding="utf-8")
    (run_dir / "2026-12-01.log").write_text("kein JSON", encoding="utf-8")
    monkeypatch.setattr(status, "RUN_DIR", run_dir)  # type: ignore[attr-defined]
    records = status.read_records("2026-12")
    assert records == [{"status": "completed"}]


def test_memory_info_ignores_configuration_headings(tmp_path: Path, monkeypatch: object) -> None:
    memory = tmp_path / "memory.md"
    memory.write_text("## Automationskonfiguration 2026-12-03\n## Lauf 2026-12-01\n", encoding="utf-8")
    monkeypatch.setattr(status, "MEMORY_FILE", memory)  # type: ignore[attr-defined]
    info = status.memory_info("2026-12")
    assert info["has_entry_for_month"] is True
    assert info["run_entries_for_month"] == ["## Lauf 2026-12-01"]


def test_broken_record_is_skipped(tmp_path: Path, monkeypatch: object) -> None:
    run_dir = tmp_path / "monthly-runs"
    run_dir.mkdir()
    (run_dir / "2026-12-01.json").write_text("{kein json", encoding="utf-8")
    monkeypatch.setattr(status, "RUN_DIR", run_dir)  # type: ignore[attr-defined]
    assert status.read_records("2026-12") == []


def _fixed_month(monkeypatch: object) -> None:
    monkeypatch.setattr(status, "local_now", lambda: dt.datetime(2026, 12, 14, 9, 0).astimezone())  # type: ignore[attr-defined]


def _run_main(tmp_path: Path, monkeypatch: object, capsys: object) -> dict[str, object]:
    run_dir = tmp_path / "monthly-runs"
    monkeypatch.setattr(status, "RUN_DIR", run_dir)  # type: ignore[attr-defined]
    monkeypatch.setattr(status, "MEMORY_FILE", tmp_path / "memory.md")  # type: ignore[attr-defined]
    _fixed_month(monkeypatch)
    assert status.main() == 0
    return json.loads(capsys.readouterr().out)  # type: ignore[attr-defined]


def test_main_reports_missing_without_any_evidence(tmp_path: Path, monkeypatch: object, capsys: object) -> None:
    result = _run_main(tmp_path, monkeypatch, capsys)
    assert result["expected_month"] == "2026-12"
    assert result["verdict"] == "missing"
    assert result["evidence"] == "none"


def test_main_uses_a_memory_run_entry_as_evidence(tmp_path: Path, monkeypatch: object, capsys: object) -> None:
    (tmp_path / "memory.md").write_text("## Workbook-Refresh 2026-12-11\n", encoding="utf-8")
    result = _run_main(tmp_path, monkeypatch, capsys)
    assert result["verdict"] == "completed"
    assert result["evidence"] == "memory"


def test_main_prefers_the_run_record(tmp_path: Path, monkeypatch: object, capsys: object) -> None:
    run_dir = tmp_path / "monthly-runs"
    run_dir.mkdir()
    (run_dir / "2026-12-01.json").write_text(
        '{"status": "completed", "started_at": "2026-12-01T12:00:00+00:00"}', encoding="utf-8"
    )
    result = _run_main(tmp_path, monkeypatch, capsys)
    assert result["verdict"] == "completed"
    assert result["evidence"] == "run_record"
