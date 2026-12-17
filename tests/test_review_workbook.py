from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import PatternFill
from review_workbook import REQUIRED_COLUMNS, review

FRESH_DAYS = 31


def iso_days_ago(days: int) -> str:
    return (date.today() - timedelta(days=days)).isoformat()


def valid_row(**overrides: object) -> dict[str, Any]:
    row: dict[str, Any] = {
        "Model / Variante": "Model A",
        "Modellidentität": "model-a",
        "AA Creator": "Creator A",
        "AA Intelligence": 60,
        "OpenRouter Input $/1M": 1.0,
        "OpenRouter Output $/1M": 2.0,
        "OpenRouter Cached Read $/1M": 0.1,
        "OpenRouter Cached Write $/1M": 1.25,
        "OpenRouter Kosten / Aufgabe": 0.01,
        "Pareto": "JA",
        "AA slug / ID": "creator-a/model-a",
        "OpenRouter model ID": "creator-a/model-a",
        "OpenRouter canonical slug": "creator-a/model-a",
        "OpenRouter display name": "Model A",
        "OR Short Context": "128K",
        "Identity match": "exact",
        "Benchmark source": "AA API",
        "Price source": "OpenRouter API",
        "AA retrieved": iso_days_ago(1),
        "OR retrieved": iso_days_ago(1),
        "Release": iso_days_ago(365),
        "Status": "verified",
        "Notes": "ok",
        "_pareto_fill": "E2F0D9",
    }
    row.update(overrides)
    return row


def build_workbook(
    path: Path,
    *,
    headers: list[str] | None = None,
    rows: list[dict[str, Any]] | None = None,
    extra_sheet_names: tuple[str, ...] = (),
) -> Path:
    columns = list(headers) if headers is not None else list(REQUIRED_COLUMNS)
    data_rows = rows if rows is not None else [valid_row()]
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    assert worksheet is not None
    worksheet.title = "Vergleich Marktplätze"
    worksheet.cell(2, 1, "OpenRouter only. OpenCode Zen und OpenAI direkt sind nicht enthalten.")
    for column_index, header in enumerate(columns, start=1):
        worksheet.cell(4, column_index, header)
    column_index_by_name = {name: index for index, name in enumerate(columns, start=1)}
    for row_offset, row in enumerate(data_rows):
        row_index = 5 + row_offset
        for name, value in row.items():
            if name.startswith("_"):
                continue
            if name not in column_index_by_name:
                continue
            worksheet.cell(row_index, column_index_by_name[name], value)
        fill_color = row.get("_pareto_fill")
        if fill_color and "Pareto" in column_index_by_name:
            pareto_cell = worksheet.cell(row_index, column_index_by_name["Pareto"])
            pareto_cell.fill = PatternFill(fill_type="solid", start_color=fill_color, end_color=fill_color)
    for sheet_name in extra_sheet_names:
        workbook.create_sheet(sheet_name)
    local = workbook.create_sheet("whichllm - local Bench")
    local.cell(1, 1, "LM Studio inventory: not updated; previous rows retained.")
    sources = workbook.create_sheet("Datenquellen")
    sources.cell(1, 1, "AA API endpoint https://example.invalid/api/v2/language/models")
    sources.cell(2, 1, "AA snapshot SHA-256: abc123")
    workbook.save(path)
    return path


def findings_by_code(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {finding["code"]: finding for finding in report["findings"]}


def test_valid_workbook_is_conformant(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "valid.xlsx",
        rows=[
            valid_row(),
            valid_row(
                **{
                    "Model / Variante": "Model B",
                    "Modellidentität": "model-b",
                    "Pareto": "JA (Free)",
                    "_pareto_fill": "DDEBF7",
                }
            ),
        ],
    )
    report = review(path, FRESH_DAYS)
    assert report["review_version"] == "1.2"
    assert report["checks"]["render_check"] == "not_run_by_python_helper"
    assert report["findings"] == []
    assert report["verdict"] == "conformant"


def test_forbidden_legacy_sheet_is_high_finding(tmp_path: Path) -> None:
    path = build_workbook(tmp_path / "legacy-sheet.xlsx", extra_sheet_names=("OpenCode Zen",))
    report = review(path, FRESH_DAYS)
    finding = findings_by_code(report)["forbidden-legacy-sheets"]
    assert finding["severity"] == "high"
    assert finding["evidence"] == ["OpenCode Zen"]
    assert report["verdict"] == "needs revision"


def test_legacy_coding_column_is_flagged(tmp_path: Path) -> None:
    headers = list(REQUIRED_COLUMNS) + ["Coding"]
    path = build_workbook(tmp_path / "legacy-column.xlsx", headers=headers)
    report = review(path, FRESH_DAYS)
    finding = findings_by_code(report)["legacy-columns"]
    assert finding["evidence"] == ["Coding"]


def test_missing_required_column_is_named(tmp_path: Path) -> None:
    headers = [name for name in REQUIRED_COLUMNS if name != "Pareto"]
    path = build_workbook(tmp_path / "missing-column.xlsx", headers=headers)
    report = review(path, FRESH_DAYS)
    finding = findings_by_code(report)["required-columns"]
    assert "Pareto" in finding["evidence"]
    assert report["verdict"] == "needs revision"


def test_invalid_pareto_value_is_flagged(tmp_path: Path) -> None:
    path = build_workbook(tmp_path / "pareto-value.xlsx", rows=[valid_row(Pareto="Yes")])
    report = review(path, FRESH_DAYS)
    assert "pareto-value" in findings_by_code(report)


def test_two_free_pareto_markers_are_flagged(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "pareto-free-count.xlsx",
        rows=[
            valid_row(Pareto="JA (Free)", **{"_pareto_fill": "DDEBF7"}),
            valid_row(
                **{
                    "Model / Variante": "Model B",
                    "Modellidentität": "model-b",
                    "Pareto": "JA (Free)",
                    "_pareto_fill": "DDEBF7",
                }
            ),
        ],
    )
    report = review(path, FRESH_DAYS)
    finding = findings_by_code(report)["pareto-free-count"]
    assert finding["severity"] == "high"
    assert len(finding["evidence"]) == 2


def test_pareto_fill_mismatch_is_medium_finding(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "pareto-fill.xlsx",
        rows=[valid_row(**{"_pareto_fill": "FF0000"})],
    )
    report = review(path, FRESH_DAYS)
    finding = findings_by_code(report)["pareto-fill"]
    assert finding["severity"] == "medium"
    assert finding["evidence"][0]["expected_fill_prefix"] == "E2F0D9"


def test_stale_retrieval_date_is_flagged_but_old_release_is_not(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "stale.xlsx",
        rows=[valid_row(**{"AA retrieved": iso_days_ago(90), "Release": iso_days_ago(365)})],
    )
    report = review(path, FRESH_DAYS)
    finding = findings_by_code(report)["freshness"]
    assert finding["severity"] == "high"
    assert report["stale_date_count"] == 1
    assert finding["evidence"][0]["column"] == "AA retrieved"
    assert all(entry["column"] != "Release" for entry in finding["evidence"])


def test_fresh_retrieval_with_old_release_is_conformant(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "fresh.xlsx",
        rows=[
            valid_row(
                **{"AA retrieved": iso_days_ago(2), "OR retrieved": iso_days_ago(2), "Release": iso_days_ago(900)}
            )
        ],
    )
    report = review(path, FRESH_DAYS)
    assert "freshness" not in findings_by_code(report)
    assert report["verdict"] == "conformant"


def test_missing_retrieval_value_is_flagged(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "missing-retrieval.xlsx",
        rows=[valid_row(**{"OR retrieved": None})],
    )
    report = review(path, FRESH_DAYS)
    finding = findings_by_code(report)["retrieval-missing"]
    assert finding["evidence"][0]["column"] == "OR retrieved"


def test_formula_error_token_is_critical(tmp_path: Path) -> None:
    path = build_workbook(tmp_path / "formula-error.xlsx")
    workbook = openpyxl.load_workbook(path)
    worksheet = workbook["Vergleich Marktplätze"]
    notes_column = list(REQUIRED_COLUMNS).index("Notes") + 1
    worksheet.cell(5, notes_column, "#DIV/0!")
    workbook.save(path)
    report = review(path, FRESH_DAYS)
    finding = findings_by_code(report)["formula-errors"]
    assert finding["severity"] == "critical"
    assert report["verdict"] == "non-conformant / blocked"


def test_defective_zip_is_reported_without_exception(tmp_path: Path) -> None:
    path = tmp_path / "broken.xlsx"
    path.write_bytes(b"not a zip archive")
    report = review(path, FRESH_DAYS)
    assert report["review_version"] == "1.2"
    assert report["verdict"] == "non-conformant / blocked"
    assert findings_by_code(report)["workbook-zip"]["severity"] == "critical"
    assert report["sheets"] == []
    assert report["checks"]["render_check"] == "not_run_by_python_helper"
