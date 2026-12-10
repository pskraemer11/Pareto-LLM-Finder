"""Offline tests for the harness-neutral monthly run status checker."""

from __future__ import annotations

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
