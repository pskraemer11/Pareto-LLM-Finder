"""Offline tests for the harness-neutral weekly run status checker."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import check_monthly_run_status as status
import pytest


def _local(year: int, month: int, day: int, hour: int, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second).astimezone()


def _frozen_now() -> dt.datetime:
    # Monday 2026-12-14 09:00 local: the expected run is the previous Monday.
    return _local(2026, 12, 14, 9)


def test_expected_run_time_returns_the_last_due_monday() -> None:
    cases: list[tuple[dt.datetime, dt.datetime]] = [
        # Monday before 14:00 -> previous Monday 14:00
        (_local(2026, 12, 14, 9), _local(2026, 12, 7, 14)),
        # Monday after 14:00 -> same Monday 14:00
        (_local(2026, 12, 14, 15), _local(2026, 12, 14, 14)),
        # Sunday -> Monday of the same week
        (_local(2026, 12, 20, 23), _local(2026, 12, 14, 14)),
        # Tuesday -> Monday of the same week
        (_local(2026, 12, 15, 8), _local(2026, 12, 14, 14)),
    ]
    for now, expected in cases:
        assert status.expected_run_time(now) == expected


def test_read_records_only_returns_records_inside_the_week(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run_dir = tmp_path / "monthly-runs"
    run_dir.mkdir()
    (run_dir / "2026-12-07.json").write_text('{"status": "completed"}', encoding="utf-8")
    (run_dir / "2026-12-13.json").write_bytes(b'\xef\xbb\xbf{"status": "failed"}')
    (run_dir / "2026-12-06.json").write_text('{"status": "completed"}', encoding="utf-8")
    (run_dir / "2026-12-14.json").write_text('{"status": "completed"}', encoding="utf-8")
    (run_dir / "2026-12-08.json").write_text("{kein json", encoding="utf-8")
    (run_dir / "2026-12-09.json").write_text('["kein dict"]', encoding="utf-8")
    (run_dir / "2026-12-10.log").write_text('{"status": "completed"}', encoding="utf-8")
    (run_dir / "kein-datum.json").write_text('{"status": "completed"}', encoding="utf-8")
    monkeypatch.setattr(status, "RUN_DIR", run_dir)
    records = status.read_records(dt.date(2026, 12, 7), dt.date(2026, 12, 13))
    assert records == [
        {"_file_date": "2026-12-07", "status": "completed"},
        {"_file_date": "2026-12-13", "status": "failed"},
    ]


def test_memory_info_counts_only_run_headings_with_a_date_inside_the_week(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    memory = tmp_path / "memory.md"
    memory.write_text(
        "## Workbook-Refresh 2026-12-11 15:00 (Nachhollauf ohne Wrapper-Protokoll)\n"
        "## Lauf 11.12.2026 15:00\n"
        "## Workbook-Refresh 06.12.2026 15:00\n"
        "## Workbook-Refresh 14.12.2026 15:00\n"
        "## Besprechung 2026-12-11\n"
        "## Automationskonfiguration 2026-12-09\n"
        "## Lauf 32.13.2026\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(status, "MEMORY_FILE", memory)
    info = status.memory_info(dt.date(2026, 12, 7), dt.date(2026, 12, 13), _frozen_now())
    assert info["file_present"] is True
    assert info["has_entry_for_week"] is True
    assert info["run_entries_for_week"] == [
        "## Workbook-Refresh 2026-12-11 15:00 (Nachhollauf ohne Wrapper-Protokoll)",
        "## Lauf 11.12.2026 15:00",
    ]
    assert info["last_heading"] == "## Lauf 32.13.2026"
    assert [entry["status"] for entry in info["entries"]] == [None, None]


def test_memory_info_reads_documented_status_and_skips_an_early_due_day_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    memory = tmp_path / "memory.md"
    memory.write_text(
        "## Workbook-Refresh 2026-12-11 15:00 (Nachhollauf)\n- Status `PARTIAL_SUCCESS`: updated.\n"
        "## Workbook-Refresh 2026-12-09 15:00\n- Status `FAILED`: aborted.\n"
        "## Workbook-Refresh 2026-12-07 09:00 Europe/Berlin\n- Status `SUCCESS`\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(status, "MEMORY_FILE", memory)
    info = status.memory_info(dt.date(2026, 12, 7), dt.date(2026, 12, 13), _frozen_now())
    assert [(entry["heading"], entry["status"], entry["run_id"]) for entry in info["entries"]] == [
        ("## Workbook-Refresh 2026-12-11 15:00 (Nachhollauf)", "PARTIAL_SUCCESS", None),
        ("## Workbook-Refresh 2026-12-09 15:00", "FAILED", None),
    ]


def _run_main(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    now: dt.datetime,
) -> dict[str, Any]:
    run_dir = tmp_path / "monthly-runs"
    run_dir.mkdir(exist_ok=True)
    monkeypatch.setattr(status, "RUN_DIR", run_dir)
    monkeypatch.setattr(status, "MEMORY_FILE", tmp_path / "memory.md")
    monkeypatch.setattr(status, "local_now", lambda: now)
    assert status.main() == 0
    return json.loads(capsys.readouterr().out)


def _write_record(tmp_path: Path, filename: str, payload: dict[str, Any]) -> None:
    run_dir = tmp_path / "monthly-runs"
    run_dir.mkdir(exist_ok=True)
    (run_dir / filename).write_text(json.dumps(payload), encoding="utf-8")


def test_main_reports_missing_without_any_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "missing"
    assert result["evidence"] == "none"
    assert result["run_records"] == 0
    assert result["expected_run_at"] == _local(2026, 12, 7, 14).isoformat(timespec="seconds")
    assert result["expected_week"] == "2026-W50"
    assert result["expected_week_start"] == "2026-12-07"
    assert result["expected_week_end"] == "2026-12-13"


def test_main_uses_a_memory_run_entry_as_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-11 15:00\n- Status `PARTIAL_SUCCESS`: updated.\n", encoding="utf-8"
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "completed"
    assert result["evidence"] == "memory"
    assert result["run_status"] == "PARTIAL_SUCCESS"
    assert result["expected_week"] == "2026-W50"
    assert result["expected_week_start"] == "2026-12-07"
    assert result["expected_week_end"] == "2026-12-13"


def test_main_reports_a_failed_memory_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-11 15:00\n- Status `FAILED`: aborted.\n", encoding="utf-8"
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "failed"
    assert result["evidence"] == "memory"
    assert result["run_status"] == "FAILED"


def test_main_reports_a_memory_entry_without_status_as_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text("## Workbook-Refresh 2026-12-11 15:00\n- Lauf geprueft.\n", encoding="utf-8")
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "memory"
    assert result["run_status"] is None


def test_main_ignores_status_words_in_prose_without_a_status_field(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-11 15:00\n"
        "- Kein Status `SUCCESS` dokumentiert. Kein Laufstatus dokumentiert. FAILED wäre ein Fehler.\n",
        encoding="utf-8",
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "memory"
    assert result["run_status"] is None


def test_main_ignores_a_memory_entry_before_the_due_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-07 09:00 Europe/Berlin\n- Status `SUCCESS`\n", encoding="utf-8"
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "missing"
    assert result["evidence"] == "none"


def test_main_rejects_a_memory_entry_for_a_future_date(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-20 15:00 Europe/Berlin\n- Status: `SUCCESS`: vorgezogen.\n", encoding="utf-8"
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _local(2026, 12, 14, 15))
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "memory"
    assert len(result["memory"]["unverified_entries"]) == 1


def test_main_uses_the_first_heading_date_for_the_future_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-21 14:10 Europe/Berlin (Datenstand 2026-12-14)\n"
        "- Status: `SUCCESS`: vorgezogen.\n",
        encoding="utf-8",
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _local(2026, 12, 17, 15))
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "memory"
    assert len(result["memory"]["unverified_entries"]) == 1


def test_main_rejects_a_memory_entry_without_time_on_any_day(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-11\n- Status: `SUCCESS`: ohne Uhrzeit.\n", encoding="utf-8"
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "memory"
    assert len(result["memory"]["unverified_entries"]) == 1


def test_main_rejects_a_monday_memory_entry_without_a_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-14\n- Status: `SUCCESS`: ohne Uhrzeit.\n", encoding="utf-8"
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _local(2026, 12, 14, 15))
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "memory"
    assert len(result["memory"]["unverified_entries"]) == 1


def test_main_accepts_a_monday_memory_entry_after_the_due_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-14 14:10 Europe/Berlin\n- Lauf-ID: manuell\n- Status: `SUCCESS`: ok.\n",
        encoding="utf-8",
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _local(2026, 12, 14, 15))
    assert result["verdict"] == "completed"
    assert result["evidence"] == "memory"
    assert result["run_status"] == "SUCCESS"
    assert result["run_id"] == "manuell"


def test_main_rejects_a_monday_memory_entry_with_a_future_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-14 15:30 Europe/Berlin\n- Status: `SUCCESS`: zu spaet.\n", encoding="utf-8"
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _local(2026, 12, 14, 15))
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "memory"
    assert len(result["memory"]["unverified_entries"]) == 1


def test_main_prefers_the_run_record_over_memory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-11 15:00\n- Lauf-ID: run-1\n- Status: `SUCCESS`: ok.\n", encoding="utf-8"
    )
    _write_record(
        tmp_path,
        "2026-12-07.json",
        {"status": "completed", "started_at": _local(2026, 12, 7, 14).isoformat(), "run_id": "run-1"},
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "completed"
    assert result["evidence"] == "run_record"
    assert result["process_status"] == "completed"
    assert result["run_status"] == "SUCCESS"
    assert result["run_id"] == "run-1"
    assert result["run_records"] == 1


def test_main_does_not_hide_a_failed_memory_status_behind_a_completed_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-09 15:00\n- Lauf-ID: run-2\n- Status: `FAILED`: abgebrochen.\n", encoding="utf-8"
    )
    _write_record(
        tmp_path,
        "2026-12-08.json",
        {"status": "completed", "started_at": _local(2026, 12, 8, 15).isoformat(), "run_id": "run-2"},
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "failed"
    assert result["evidence"] == "run_record"
    assert result["process_status"] == "completed"
    assert result["run_status"] == "FAILED"


def test_main_requires_a_documented_memory_status_for_a_completed_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_record(
        tmp_path,
        "2026-12-08.json",
        {"status": "completed", "started_at": _local(2026, 12, 8, 15).isoformat(), "run_id": "run-3"},
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "run_record"
    assert result["process_status"] == "completed"
    assert result["run_status"] is None


def test_main_does_not_match_a_record_to_a_memory_entry_with_a_different_run_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-09 14:10 Europe/Berlin\n"
        "- Lauf-ID: 2026-12-09-141000\n- Status: `SUCCESS`: frueherer Lauf.\n",
        encoding="utf-8",
    )
    _write_record(
        tmp_path,
        "2026-12-09.json",
        {
            "status": "completed",
            "started_at": _local(2026, 12, 9, 14, 50).isoformat(),
            "run_id": "2026-12-09-145000",
        },
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "run_record"
    assert result["process_status"] == "completed"
    assert result["run_status"] is None
    assert result["run_id"] == "2026-12-09-145000"


def test_main_selects_the_latest_memory_entry_by_run_date_not_text_position(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-11 15:00 (juenger)\n- Status `FAILED`: abgebrochen.\n"
        "## Workbook-Refresh 2026-12-09 15:00 (aelter, nachgetragen)\n- Status `SUCCESS`: ok.\n",
        encoding="utf-8",
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "failed"
    assert result["evidence"] == "memory"
    assert result["run_status"] == "FAILED"


def test_main_reports_a_newer_manual_memory_failure_over_an_earlier_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-07 14:10 Europe/Berlin\n"
        "- Lauf-ID: run-1\n- Status: `SUCCESS`: ok.\n"
        "## Workbook-Refresh 2026-12-08 10:00 Europe/Berlin\n"
        "- Lauf-ID: manuell\n- Status: `FAILED`: abgebrochen.\n",
        encoding="utf-8",
    )
    _write_record(
        tmp_path,
        "2026-12-07.json",
        {
            "status": "completed",
            "started_at": _local(2026, 12, 7, 14).isoformat(),
            "finished_at": _local(2026, 12, 7, 14, 50).isoformat(),
            "run_id": "run-1",
        },
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "failed"
    assert result["evidence"] == "memory"
    assert result["run_status"] == "FAILED"
    assert result["run_id"] == "manuell"


def test_main_reports_unknown_when_an_unverified_entry_could_be_newer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-14 15:00 Europe/Berlin\n"
        "- Lauf-ID: r1\n- Status: `SUCCESS`: ok.\n"
        "## Workbook-Refresh 2026-12-15\n"
        "- Lauf-ID: manuell\n- Status: `FAILED`: ohne Uhrzeit.\n",
        encoding="utf-8",
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _local(2026, 12, 17, 15))
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "memory"


def test_main_reports_unknown_for_a_same_minute_record_and_memory_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "memory.md").write_text(
        "## Workbook-Refresh 2026-12-07 14:10 Europe/Berlin\n"
        "- Lauf-ID: run-1\n- Status: `SUCCESS`: ok.\n"
        "## Workbook-Refresh 2026-12-07 14:20 Europe/Berlin\n"
        "- Lauf-ID: manuell\n- Status: `FAILED`: abgebrochen.\n",
        encoding="utf-8",
    )
    _write_record(
        tmp_path,
        "2026-12-07.json",
        {
            "status": "completed",
            "started_at": _local(2026, 12, 7, 14).isoformat(),
            "finished_at": _local(2026, 12, 7, 14, 20, 10).isoformat(),
            "run_id": "run-1",
        },
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "run_record"


def test_main_ignores_a_run_record_before_the_due_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_record(
        tmp_path,
        "2026-12-07.json",
        {
            "status": "completed",
            "started_at": _local(2026, 12, 7, 9).isoformat(),
            "finished_at": _local(2026, 12, 7, 9, 5).isoformat(),
        },
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "missing"
    assert result["evidence"] == "none"
    assert result["run_records"] == 0
    assert result["premature_records"] == 1


def test_main_reports_a_failed_run_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_record(
        tmp_path,
        "2026-12-08.json",
        {"status": "failed", "started_at": _local(2026, 12, 8, 15).isoformat()},
    )
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "failed"
    assert result["evidence"] == "run_record"


def test_main_marks_a_completed_record_without_valid_timestamp_as_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_record(tmp_path, "2026-12-08.json", {"status": "completed"})
    result = _run_main(tmp_path, monkeypatch, capsys, _frozen_now())
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "run_record"
    assert result["run_records"] == 0
    assert result["unverified_records"] == 1


def test_main_marks_a_record_started_in_the_future_as_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    now = _frozen_now()
    _write_record(
        tmp_path,
        "2026-12-08.json",
        {"status": "completed", "started_at": (now + dt.timedelta(hours=1)).isoformat()},
    )
    result = _run_main(tmp_path, monkeypatch, capsys, now)
    assert result["verdict"] == "unknown"
    assert result["evidence"] == "run_record"
    assert result["run_records"] == 0
    assert result["unverified_records"] == 1


def test_main_reports_a_recent_started_run_as_running(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    now = _local(2026, 12, 14, 14, 10)
    started = now - dt.timedelta(minutes=10)
    _write_record(tmp_path, "2026-12-14.json", {"started_at": started.isoformat(timespec="seconds")})
    result = _run_main(tmp_path, monkeypatch, capsys, now)
    assert result["verdict"] == "running"
    assert result["evidence"] == "run_record"
    assert result["age_minutes"] == 10.0


def test_main_reports_an_old_started_run_as_stalled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    now = _local(2026, 12, 14, 16, 10)
    started = _local(2026, 12, 14, 14)
    _write_record(tmp_path, "2026-12-14.json", {"started_at": started.isoformat(timespec="seconds")})
    result = _run_main(tmp_path, monkeypatch, capsys, now)
    assert result["verdict"] == "stalled"
    assert result["evidence"] == "run_record"
    assert result["age_minutes"] == 130.0
