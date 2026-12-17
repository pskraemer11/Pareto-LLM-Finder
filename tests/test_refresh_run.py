"""End-to-end offline tests for refresh_workbook.run() in a temporary root."""

from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, NoReturn

import openpyxl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))

import refresh_workbook

RUN_DATE = "2026-12-17"
COMPACT_RUN_DATE = "20261217"
PLAIN_SOURCE_NAME = "Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx"
DATED_SOURCE_NAME = "Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v28.xlsx"
INPUT_NAME = "cost-profile-log.csv"


@pytest.fixture(autouse=True)
def _preserve_refresh_globals() -> Iterator[None]:
    saved = (
        refresh_workbook.ROOT,
        refresh_workbook.WORKBOOK,
        refresh_workbook.RUN_DATE,
        refresh_workbook.BACKUP,
        refresh_workbook.UPDATED,
        refresh_workbook.OUTPUT,
        refresh_workbook.DATA_DIR,
        refresh_workbook.LOG_REPORT,
    )
    yield
    (
        refresh_workbook.ROOT,
        refresh_workbook.WORKBOOK,
        refresh_workbook.RUN_DATE,
        refresh_workbook.BACKUP,
        refresh_workbook.UPDATED,
        refresh_workbook.OUTPUT,
        refresh_workbook.DATA_DIR,
        refresh_workbook.LOG_REPORT,
    ) = saved


def _forbid_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(*_args: object, **_kwargs: object) -> NoReturn:
        raise AssertionError("network fetch must not be called in this test")

    monkeypatch.setattr(refresh_workbook, "fetch_aa", _fail)
    monkeypatch.setattr(refresh_workbook, "fetch_openrouter_models", _fail)


def _fresh_timestamp() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def _today() -> date:
    return date.today()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _file_hashes(root: Path) -> dict[str, str]:
    return {path.relative_to(root).as_posix(): _sha256(path) for path in sorted(root.rglob("*")) if path.is_file()}


def _write_source_workbook(path: Path) -> Path:
    wb = openpyxl.Workbook()
    compare = wb.active
    assert compare is not None
    compare.title = "Vergleich Marktplätze"
    compare["A4"] = "Model / Variante"
    compare["A5"] = "placeholder row replaced by the refresh"

    local = wb.create_sheet("whichllm - local Bench")
    local["A1"] = "Local LM Studio bench"
    local["A3"] = "Snapshot sample from the previous LM Studio inventory; retained rows below."
    local["A12"] = "Model"
    local["B12"] = "Status"
    local["A13"] = "Test Local Model"
    local["B13"] = "installed"

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def _aa_rows(today: date) -> list[dict[str, Any]]:
    return [
        {
            "id": "aa-alpha-model",
            "slug": "alpha-model",
            "name": "Alpha Model",
            "model_creator": {"name": "Vendor"},
            "evaluations": {"artificial_analysis_intelligence_index": 50.0},
            "release_date": (today - timedelta(days=365)).isoformat(),
        },
        {
            "id": "aa-beta-model",
            "slug": "beta-model",
            "name": "Beta Model",
            "model_creator": {"name": "Vendor"},
            "evaluations": {"artificial_analysis_intelligence_index": 60.0},
            "release_date": (today - timedelta(days=365)).isoformat(),
        },
    ]


def _or_models(today: date) -> list[dict[str, Any]]:
    return [
        {
            "id": "vendor/alpha-model",
            "canonical_slug": "vendor/alpha-model",
            "name": "Alpha Model",
            "context_length": 131072,
            "created": (today - timedelta(days=365)).isoformat(),
            "pricing": {
                "prompt": "0.000001",
                "completion": "0.000002",
                "input_cache_read": "0.0000005",
                "input_cache_write": "0.0000005",
            },
        },
        {
            "id": "vendor/beta-model",
            "canonical_slug": "vendor/beta-model",
            "name": "Beta Model",
            "context_length": 131072,
            "created": (today - timedelta(days=365)).isoformat(),
            "pricing": {
                "prompt": "0.000002",
                "completion": "0.000004",
                "input_cache_read": "0.000001",
                "input_cache_write": "0.000001",
            },
        },
    ]


def _cost_profile_report_for_run(today: date) -> dict[str, Any]:
    without_cache = {
        "rows": 10,
        "task_share": 0.5,
        "average_tokens_per_task": {"input_uncached": 100.0, "cache": 0.0, "output": 20.0},
        "actual_cost": {
            "cost_total_average_usd_per_row": 0.1,
            "cost_total_sum_usd": 1.0,
            "cost_share_of_observed_total": 0.5,
            "cache_cost_adjustment_sum_usd": 0.0,
        },
    }
    with_cache = {
        "rows": 10,
        "task_share": 0.5,
        "average_tokens_per_task": {"input_uncached": 100.0, "cache": 10.0, "output": 20.0},
        "actual_cost": {
            "cost_total_average_usd_per_row": 0.1,
            "cost_total_sum_usd": 1.0,
            "cost_share_of_observed_total": 0.5,
            "cache_cost_adjustment_sum_usd": 0.0,
        },
    }
    return {
        "grain": "explorer_requests",
        "input": INPUT_NAME,
        "row_count": 2,
        "date_range": {
            "min": (today - timedelta(days=30)).isoformat(),
            "max": today.isoformat(),
        },
        "weighted_cost_profile": {
            "profiles": {"without_cache": without_cache, "with_cache": with_cache},
            "standard_task_uncached_tokens": {
                "without_cache": 100.0,
                "with_cache": 80.0,
                "source": "derived from joined explorer requests",
            },
            "actual_cost_reconciliation": {
                "observed_average_cost_usd_per_task": 0.1,
                "observed_total_cost_usd": 2.0,
            },
        },
        "billing_reconciliation": {
            "observed_log_cost_total_usd": 2.0,
            "provided_account_consumption_usd": 116.0,
            "status": "deviates_from_user_reported_total",
        },
    }


def _build_offline_root(root: Path, *, source_name: str = PLAIN_SOURCE_NAME) -> dict[str, Path]:
    workbook_dir = root / "workbook"
    data_dir = root / "data"
    analysis_dir = root / "analysis"
    for directory in (workbook_dir, data_dir, analysis_dir):
        directory.mkdir(parents=True, exist_ok=True)

    today = _today()
    retrieved_at = _fresh_timestamp()
    source = _write_source_workbook(workbook_dir / source_name)

    aa_snapshot = data_dir / "artificial-analysis-free-snapshot-test.json"
    aa_snapshot.write_text(
        json.dumps(
            {
                "data": _aa_rows(today),
                "meta": {
                    "source_url": refresh_workbook.AA_URL,
                    "documentation_url": refresh_workbook.AA_DOCS,
                    "retrieved_at_utc": retrieved_at,
                    "pages": 1,
                    "records": 2,
                    "has_more_final": False,
                    "page_size": 2,
                    "intelligence_index_version": "test-v1",
                    "tier": "free",
                },
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    or_snapshot = data_dir / "openrouter-models-snapshot-test.json"
    or_snapshot.write_text(
        json.dumps(
            {
                "data": _or_models(today),
                "meta": {
                    "source_url": refresh_workbook.OR_MODELS_URL,
                    "query_filters": {"max_price": 2},
                    "retrieved_at_utc": retrieved_at,
                    "records": 2,
                },
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    input_csv = data_dir / INPUT_NAME
    input_csv.write_text("model,cost_total\nAlpha Model,0.1\nBeta Model,0.2\n", encoding="utf-8")

    report = analysis_dir / "report.json"
    report.write_text(
        json.dumps(_cost_profile_report_for_run(today), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return {
        "workbook": source,
        "data_dir": data_dir,
        "report": report,
        "aa_snapshot": aa_snapshot,
        "or_snapshot": or_snapshot,
        "input_csv": input_csv,
    }


def _make_args(
    root: Path,
    paths: dict[str, Path],
    *,
    workbook: Path | None,
    output: Path | None = None,
    report: Path | None = None,
    offline: bool = True,
    dry_run: bool = False,
) -> Any:
    argv = [
        "--root",
        str(root),
        "--run-date",
        RUN_DATE,
        "--data-dir",
        str(paths["data_dir"]),
        "--report",
        str(report if report is not None else paths["report"]),
    ]
    if workbook is not None:
        argv.extend(["--workbook", str(workbook)])
    if output is not None:
        argv.extend(["--output", str(output)])
    if offline:
        argv.append("--offline")
    if dry_run:
        argv.append("--dry-run")
    return refresh_workbook.build_parser().parse_args(argv)


def _printed_json(capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    captured = capsys.readouterr().out.strip()
    assert captured
    parsed = json.loads(captured)
    assert isinstance(parsed, dict)
    return parsed


def test_run_dry_run_writes_nothing_and_plans_paths(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _forbid_network(monkeypatch)
    root = tmp_path / "project"
    paths = _build_offline_root(root)
    before = _file_hashes(root)

    plan = refresh_workbook.run(_make_args(root, paths, workbook=paths["workbook"], offline=True, dry_run=True))
    printed = _printed_json(capsys)

    assert printed == plan
    assert plan["dry_run"] is True
    assert plan["offline"] is True
    assert plan["run_date"] == RUN_DATE
    assert plan["writes"] == []
    assert plan["workbook_exists"] is True
    assert plan["output_exists"] is False
    assert plan["backup_exists"] is False
    assert plan["report_exists"] is True
    assert plan["data_dir_exists"] is True
    assert Path(str(plan["workbook"])).name == paths["workbook"].name
    assert Path(str(plan["output"])).name == (
        f"Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_{COMPACT_RUN_DATE}_v2.xlsx"
    )
    assert Path(str(plan["backup"])).name == (
        f"Preisvergleich OpenCode Go+Zen, Marktplätze.backup_{COMPACT_RUN_DATE}.xlsx"
    )
    assert plan["steps"]
    assert _file_hashes(root) == before


def test_run_offline_creates_valid_output_and_identical_backup(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from review_workbook import review

    _forbid_network(monkeypatch)
    root = tmp_path / "project"
    paths = _build_offline_root(root)
    source = paths["workbook"]
    source_hash = _sha256(source)

    summary = refresh_workbook.run(_make_args(root, paths, workbook=source, offline=True))
    printed = _printed_json(capsys)

    expected_output = (
        root / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_{COMPACT_RUN_DATE}_v2.xlsx"
    )
    expected_backup = root / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktplätze.backup_{COMPACT_RUN_DATE}.xlsx"
    assert printed == summary
    assert summary["dry_run"] is False
    assert summary["offline"] is True
    assert summary["aa_records"] == 2
    assert summary["or_models"] == 2
    assert summary["or_priced_short"] == 2
    assert summary["pareto_rows"] == 2
    assert summary["pareto_free_rows"] == 0
    assert summary["intelligence_chart_rows"] == 2
    assert summary["comparison"]["rows"] == 2
    assert summary["comparison"]["matched_rows"] == 2
    assert Path(str(summary["updated"])).name == expected_output.name
    assert Path(str(summary["backup"])).name == expected_backup.name

    assert expected_output.is_file()
    assert expected_backup.is_file()
    assert _sha256(source) == source_hash
    assert expected_backup.read_bytes() == source.read_bytes()
    assert _sha256(expected_output) != source_hash

    workbook = openpyxl.load_workbook(expected_output)
    try:
        assert "Vergleich Marktplätze" in workbook.sheetnames
        assert "Kostenprofil OpenRouter" in workbook.sheetnames
        assert "Datenquellen" in workbook.sheetnames
        assert "LM Studio Status" in workbook.sheetnames
        assert "whichllm - local Bench" in workbook.sheetnames
        compare = workbook["Vergleich Marktplätze"]
        assert compare["D4"].value == "AA Intelligence"
        assert {compare["A5"].value, compare["A6"].value} == {"Alpha Model", "Beta Model"}
        assert {compare["J5"].value, compare["J6"].value} == {"JA"}
    finally:
        workbook.close()

    report = review(expected_output, freshness_days=31)
    # Production footnotes in the comparison sheet have no retrieval dates, so
    # review_workbook can report the medium retrieval-missing finding for those
    # note rows. That is documented here instead of changing production code;
    # critical/high findings must not occur for this matched two-model fixture.
    severe = [finding for finding in report["findings"] if finding["severity"] in {"critical", "high"}]
    assert severe == []
    assert {finding["code"] for finding in report["findings"]} <= {"retrieval-missing"}
    assert report["verdict"] in {"conformant", "partially conformant"}
    assert report["checks"]["openpyxl_reopen"] is True
    assert report["checks"]["zip_integrity"] is True


def test_run_same_day_numbering_preserves_existing_files(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _forbid_network(monkeypatch)
    root = tmp_path / "project"
    # No explicit --workbook here: the dated source from 2026-10-15 is picked by
    # _default_source_workbook, and dated outputs for RUN_DATE are excluded.
    paths = _build_offline_root(root, source_name=DATED_SOURCE_NAME)
    source = paths["workbook"]
    source_hash = _sha256(source)

    first = refresh_workbook.run(_make_args(root, paths, workbook=None, offline=True))
    capsys.readouterr()
    first_output = (
        root / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_{COMPACT_RUN_DATE}_v2.xlsx"
    )
    first_backup = root / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktplätze.backup_{COMPACT_RUN_DATE}.xlsx"
    assert Path(str(first["updated"])).name == first_output.name
    assert Path(str(first["backup"])).name == first_backup.name
    first_output_hash = _sha256(first_output)
    first_backup_hash = _sha256(first_backup)

    second = refresh_workbook.run(_make_args(root, paths, workbook=None, offline=True))
    capsys.readouterr()
    second_output = (
        root / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_{COMPACT_RUN_DATE}_v3.xlsx"
    )
    second_backup = root / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktplätze.backup_{COMPACT_RUN_DATE}_v2.xlsx"

    assert Path(str(second["updated"])).name == second_output.name
    assert Path(str(second["backup"])).name == second_backup.name
    assert second_output.is_file()
    assert second_backup.is_file()
    assert _sha256(first_output) == first_output_hash
    assert _sha256(first_backup) == first_backup_hash
    assert _sha256(source) == source_hash
    # The second backup is byte-identical to the original source, not to the
    # first output; the second run therefore did not take the first output as
    # its source workbook.
    assert second_backup.read_bytes() == source.read_bytes()
    assert _sha256(second_backup) != first_output_hash


def test_run_missing_snapshot_raises_without_network_after_initial_copy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _forbid_network(monkeypatch)
    root = tmp_path / "project"
    paths = _build_offline_root(root)
    paths["aa_snapshot"].unlink()
    paths["or_snapshot"].unlink()
    source = paths["workbook"]
    source_hash = _sha256(source)
    expected_output = (
        root / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_{COMPACT_RUN_DATE}_v2.xlsx"
    )
    expected_backup = root / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktplätze.backup_{COMPACT_RUN_DATE}.xlsx"

    with pytest.raises(FileNotFoundError):
        refresh_workbook.run(_make_args(root, paths, workbook=source, offline=True))

    assert _sha256(source) == source_hash
    # Characterization of the current run() order: backup and output are copied
    # before the offline snapshots are loaded, so those copies remain after
    # this failure. The source workbook itself is untouched.
    assert expected_backup.read_bytes() == source.read_bytes()
    assert expected_output.read_bytes() == source.read_bytes()


def test_run_refuses_existing_explicit_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _forbid_network(monkeypatch)
    root = tmp_path / "project"
    paths = _build_offline_root(root)
    source = paths["workbook"]
    existing_output = root / "workbook" / "explicit-output.xlsx"
    existing_output.write_bytes(b"keep me")
    before = _file_hashes(root)

    with pytest.raises(ValueError, match="already exists"):
        refresh_workbook.run(_make_args(root, paths, workbook=source, output=existing_output, offline=True))

    assert existing_output.read_bytes() == b"keep me"
    assert _file_hashes(root) == before


def test_run_missing_source_workbook_raises_without_writes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _forbid_network(monkeypatch)
    root = tmp_path / "project"
    paths = _build_offline_root(root)
    missing_source = root / "workbook" / "missing-source.xlsx"
    before = _file_hashes(root)

    with pytest.raises(FileNotFoundError):
        refresh_workbook.run(_make_args(root, paths, workbook=missing_source, offline=True))

    assert _file_hashes(root) == before


def test_run_missing_report_raises_without_writes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _forbid_network(monkeypatch)
    root = tmp_path / "project"
    paths = _build_offline_root(root)
    missing_report = root / "analysis" / "missing-report.json"
    before = _file_hashes(root)

    with pytest.raises(FileNotFoundError):
        refresh_workbook.run(_make_args(root, paths, workbook=paths["workbook"], report=missing_report, offline=True))

    assert _file_hashes(root) == before
