from __future__ import annotations

import struct
import zipfile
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


def rewrite_zip_member(source: Path, dest: Path, member: str, content: bytes) -> Path:
    with zipfile.ZipFile(source) as zin, zipfile.ZipFile(dest, "w") as zout:
        for item in zin.infolist():
            data = content if item.filename == member else zin.read(item.filename)
            zout.writestr(item, data)
    return dest


def copy_zip_without_member(source: Path, dest: Path, member: str) -> Path:
    with zipfile.ZipFile(source) as zin, zipfile.ZipFile(dest, "w") as zout:
        for item in zin.infolist():
            if item.filename != member:
                zout.writestr(item, zin.read(item.filename))
    return dest


def stored_copy(source: Path, dest: Path) -> Path:
    with zipfile.ZipFile(source) as zin, zipfile.ZipFile(dest, "w") as zout:
        for item in zin.infolist():
            info = zipfile.ZipInfo(item.filename, date_time=item.date_time)
            info.compress_type = zipfile.ZIP_STORED
            zout.writestr(info, zin.read(item.filename))
    return dest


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


def test_retrieval_date_at_freshness_boundary_is_fresh_and_one_day_older_is_stale(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "freshness-boundary.xlsx",
        rows=[
            valid_row(**{"AA retrieved": iso_days_ago(FRESH_DAYS), "OR retrieved": iso_days_ago(FRESH_DAYS)}),
            valid_row(
                **{
                    "Model / Variante": "Model B",
                    "Modellidentität": "model-b",
                    "AA retrieved": iso_days_ago(FRESH_DAYS + 1),
                    "OR retrieved": iso_days_ago(FRESH_DAYS),
                }
            ),
        ],
    )
    report = review(path, FRESH_DAYS)
    finding = findings_by_code(report)["freshness"]
    assert report["stale_date_count"] == 1
    assert len(finding["evidence"]) == 1
    assert finding["evidence"][0]["column"] == "AA retrieved"
    assert finding["evidence"][0]["age_days"] == str(FRESH_DAYS + 1)
    assert all(entry["age_days"] != str(FRESH_DAYS) for entry in finding["evidence"])
    assert report["verdict"] == "needs revision"


def test_multiple_paid_pareto_markers_with_single_free_marker_are_allowed(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "pareto-multiple-ja.xlsx",
        rows=[
            valid_row(),
            valid_row(**{"Model / Variante": "Model B", "Modellidentität": "model-b"}),
            valid_row(**{"Model / Variante": "Model C", "Modellidentität": "model-c"}),
            valid_row(
                **{
                    "Model / Variante": "Model D",
                    "Modellidentität": "model-d",
                    "Pareto": "JA (Free)",
                    "_pareto_fill": "DDEBF7",
                }
            ),
        ],
    )
    report = review(path, FRESH_DAYS)
    assert "pareto-free-count" not in findings_by_code(report)
    assert report["findings"] == []
    assert report["verdict"] == "conformant"


def test_pareto_fill_with_alpha_prefix_is_accepted(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "pareto-fill-alpha.xlsx",
        rows=[
            valid_row(**{"_pareto_fill": "FFE2F0D9"}),
            valid_row(
                **{
                    "Model / Variante": "Model B",
                    "Modellidentität": "model-b",
                    "Pareto": "JA (Free)",
                    "_pareto_fill": "FFDDEBF7",
                }
            ),
        ],
    )
    report = review(path, FRESH_DAYS)
    assert "pareto-fill" not in findings_by_code(report)
    assert report["findings"] == []
    assert report["verdict"] == "conformant"


def test_pareto_fill_in_another_cell_of_same_row_is_accepted(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "pareto-fill-other-cell.xlsx",
        rows=[valid_row(**{"_pareto_fill": None})],
    )
    workbook = openpyxl.load_workbook(path)
    worksheet = workbook["Vergleich Marktplätze"]
    worksheet.cell(5, 1).fill = PatternFill(fill_type="solid", start_color="E2F0D9", end_color="E2F0D9")
    workbook.save(path)
    report = review(path, FRESH_DAYS)
    assert "pareto-fill" not in findings_by_code(report)
    assert report["findings"] == []
    assert report["verdict"] == "conformant"


def test_valid_zip_with_broken_workbook_xml_is_reported_without_exception(tmp_path: Path) -> None:
    source = build_workbook(tmp_path / "valid-source.xlsx")
    path = rewrite_zip_member(source, tmp_path / "broken-workbook-xml.xlsx", "xl/workbook.xml", b"<workbook><unclosed")
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
    report = review(path, FRESH_DAYS)
    assert report["verdict"] == "non-conformant / blocked"
    assert findings_by_code(report)["workbook-zip"]["severity"] == "critical"
    assert report["sheets"] == []
    assert report["checks"]["openpyxl_reopen"] is False
    assert report["checks"]["zip_integrity"] is False


def test_valid_zip_without_workbook_xml_member_is_reported_without_exception(tmp_path: Path) -> None:
    source = build_workbook(tmp_path / "valid-source.xlsx")
    path = copy_zip_without_member(source, tmp_path / "missing-workbook-xml.xlsx", "xl/workbook.xml")
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
    report = review(path, FRESH_DAYS)
    assert report["verdict"] == "non-conformant / blocked"
    assert findings_by_code(report)["workbook-zip"]["severity"] == "critical"
    assert report["sheets"] == []
    assert report["checks"]["openpyxl_reopen"] is False
    assert report["checks"]["zip_integrity"] is False


def test_zip_member_crc_error_detected_by_testzip_is_critical(tmp_path: Path) -> None:
    source = build_workbook(tmp_path / "valid-source.xlsx")
    stored = stored_copy(source, tmp_path / "stored.xlsx")
    raw = bytearray(stored.read_bytes())
    with zipfile.ZipFile(stored) as archive:
        info = archive.getinfo("[Content_Types].xml")
    filename_length, extra_length = struct.unpack_from("<HH", raw, info.header_offset + 26)
    data_start = info.header_offset + 30 + filename_length + extra_length
    raw[data_start] ^= 0xFF
    path = tmp_path / "crc-broken.xlsx"
    path.write_bytes(bytes(raw))
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() == "[Content_Types].xml"
    report = review(path, FRESH_DAYS)
    assert report["verdict"] == "non-conformant / blocked"
    assert findings_by_code(report)["workbook-zip"]["severity"] == "critical"
    assert report["zip_testzip"] == "[Content_Types].xml"
    assert report["checks"]["zip_integrity"] is False


def test_combined_stale_missing_and_invalid_pareto_findings_and_verdict(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "combined-findings.xlsx",
        rows=[valid_row(**{"AA retrieved": None, "OR retrieved": iso_days_ago(90), "Pareto": "Yes"})],
    )
    report = review(path, FRESH_DAYS)
    findings = findings_by_code(report)
    assert findings["freshness"]["severity"] == "high"
    assert findings["pareto-value"]["severity"] == "high"
    assert findings["retrieval-missing"]["severity"] == "medium"
    assert findings["retrieval-missing"]["evidence"][0]["column"] == "AA retrieved"
    assert report["stale_date_count"] == 1
    assert report["verdict"] == "needs revision"


def test_medium_only_findings_are_partially_conformant(tmp_path: Path) -> None:
    path = build_workbook(
        tmp_path / "medium-only.xlsx",
        rows=[valid_row(**{"_pareto_fill": "FF0000"})],
    )
    report = review(path, FRESH_DAYS)
    assert report["findings"] != []
    assert all(finding["severity"] == "medium" for finding in report["findings"])
    assert "pareto-fill" in findings_by_code(report)
    assert report["verdict"] == "partially conformant"


def test_missing_retrieval_is_ignored_for_absent_source(tmp_path: Path) -> None:
    aa_only = valid_row(
        **{
            "Model / Variante": "AA Only",
            "Modellidentität": "aa-only",
            "OpenRouter Input $/1M": None,
            "OpenRouter Output $/1M": None,
            "OpenRouter Cached Read $/1M": None,
            "OpenRouter Cached Write $/1M": None,
            "OpenRouter model ID": None,
            "OpenRouter canonical slug": None,
            "OpenRouter display name": None,
            "OR Short Context": None,
            "Identity match": "AA only; no OpenRouter identity match",
            "Price source": "unverified: no OpenRouter price match",
            "OR retrieved": None,
            "Status": "AA benchmark only",
            "Pareto": None,
            "_pareto_fill": None,
        }
    )
    or_only = valid_row(
        **{
            "Model / Variante": "OR Only",
            "Modellidentität": "or-only",
            "AA Intelligence": None,
            "AA slug / ID": None,
            "AA retrieved": None,
            "Identity match": "OpenRouter only; no AA identity match",
            "Benchmark source": "unverified",
            "Status": "OpenRouter price only",
            "Pareto": None,
            "_pareto_fill": None,
        }
    )
    path = build_workbook(tmp_path / "one-sided-rows.xlsx", rows=[aa_only, or_only])
    report = review(path, FRESH_DAYS)
    assert "retrieval-missing" not in findings_by_code(report)
    assert report["verdict"] == "conformant"


def test_cost_magic_number_ignores_thousand_scaling_and_flags_ten_multiplier(tmp_path: Path) -> None:
    scaled = build_workbook(tmp_path / "scaled.xlsx")
    scaled_wb = openpyxl.load_workbook(scaled)
    scaled_wb.create_sheet("AA Intelligence vs OR Kosten")["H6"] = "=G10*1000"
    scaled_wb.save(scaled)
    scaled_report = review(scaled, FRESH_DAYS)
    assert "cost-magic-number" not in findings_by_code(scaled_report)

    magic = build_workbook(tmp_path / "magic.xlsx")
    magic_wb = openpyxl.load_workbook(magic)
    magic_wb.create_sheet("AA Intelligence vs OR Kosten")["H6"] = "=G6*10"
    magic_wb.save(magic)
    magic_report = review(magic, FRESH_DAYS)
    assert findings_by_code(magic_report)["cost-magic-number"]["severity"] == "medium"
