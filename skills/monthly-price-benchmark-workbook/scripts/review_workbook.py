from __future__ import annotations

import argparse
import json
import re
import zipfile
import zlib
from datetime import date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any
from xml.etree.ElementTree import ParseError

import openpyxl
from openpyxl.utils.exceptions import InvalidFileException

if TYPE_CHECKING:
    from collections.abc import Iterator


ERROR_TOKENS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!"}
DATE_PATTERNS = (
    re.compile(r"(?P<day>\d{2})\.(?P<month>\d{2})\.(?P<year>20\d{2})"),
    re.compile(r"(?P<year>20\d{2})-(?P<month>\d{2})-(?P<day>\d{2})"),
)
REQUIRED_SHEETS = {"Vergleich Marktplätze"}
FORBIDDEN_LEGACY_SHEETS = {"OpenCode Zen", "OpenAI_ChatGPT", "OpenRouter Modelle", "OpenRouter Free"}
HEADER_ROW = 4
REQUIRED_COLUMNS = (
    "Model / Variante",
    "Modellidentität",
    "AA Creator",
    "AA Intelligence",
    "OpenRouter Input $/1M",
    "OpenRouter Output $/1M",
    "OpenRouter Cached Read $/1M",
    "OpenRouter Cached Write $/1M",
    "OpenRouter Kosten / Aufgabe",
    "Pareto",
    "AA slug / ID",
    "OpenRouter model ID",
    "OpenRouter canonical slug",
    "OpenRouter display name",
    "OR Short Context",
    "Identity match",
    "Benchmark source",
    "Price source",
    "AA retrieved",
    "OR retrieved",
    "Release",
    "Status",
    "Notes",
)
RETRIEVAL_COLUMNS = ("AA retrieved", "OR retrieved")
LEGACY_COLUMN_TOKENS = ("coding", "agentic")
PARETO_JA = "JA"
PARETO_JA_FREE = "JA (Free)"
PARETO_FILLS = {PARETO_JA: "E2F0D9", PARETO_JA_FREE: "DDEBF7"}
LOCAL_INVENTORY_MARKERS = ("lm studio", "model-list.json", "gguf-liste", "installed", "inventory")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only conformance review for the weekly price/benchmark workbook."
    )
    parser.add_argument("--workbook", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--freshness-days", type=int, default=31)
    return parser.parse_args()


def iter_cells(workbook: openpyxl.Workbook) -> Iterator[tuple[Any, Any]]:
    for worksheet in workbook.worksheets:
        for row in worksheet.iter_rows():
            for cell in row:
                if cell.value is not None:
                    yield worksheet, cell


def text_inventory(workbook: openpyxl.Workbook) -> tuple[str, dict[str, list[str]]]:
    by_sheet: dict[str, list[str]] = {}
    pieces: list[str] = []
    for worksheet, cell in iter_cells(workbook):
        if isinstance(cell.value, str):
            value = cell.value.strip()
            by_sheet.setdefault(worksheet.title, []).append(value)
            pieces.append(value.lower())
    return "\n".join(pieces), by_sheet


def date_hits(text: str) -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    for pattern in DATE_PATTERNS:
        for match in pattern.finditer(text):
            try:
                parsed = date(int(match.group("year")), int(match.group("month")), int(match.group("day")))
            except ValueError:
                continue
            hits.append({"text": match.group(0), "date": parsed.isoformat()})
    return hits


def has_cell_value(value: Any) -> bool:
    return value is not None and not (isinstance(value, str) and not value.strip())


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def retrieval_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        hits = date_hits(value)
        if hits:
            return date.fromisoformat(hits[0]["date"])
    return None


def make_finding(
    code: str, severity: str, confidence: str, message: str, evidence: Any, remediation: str
) -> dict[str, Any]:
    return {
        "code": code,
        "severity": severity,
        "confidence": confidence,
        "message": message,
        "evidence": evidence,
        "remediation": remediation,
    }


def verdict_for(findings: list[dict[str, Any]]) -> str:
    if any(item["severity"] == "critical" for item in findings):
        return "non-conformant / blocked"
    if any(item["severity"] == "high" for item in findings):
        return "needs revision"
    if findings:
        return "partially conformant"
    return "conformant"


def cell_fill_rgb(cell: Any) -> str | None:
    try:
        rgb = cell.fill.start_color.rgb
    except AttributeError:
        return None
    return rgb if isinstance(rgb, str) else None


def fill_matches_expected(cell: Any, expected_prefix: str) -> bool:
    rgb = cell_fill_rgb(cell)
    # openpyxl stores a 6-digit colour with an alpha prefix (e.g. 00E2F0D9),
    # so the expected RGB is the suffix rather than the literal start.
    return rgb is not None and rgb.upper().endswith(expected_prefix)


def row_fill_matches(worksheet: Any, row: int, expected_prefix: str) -> bool:
    for column in range(1, worksheet.max_column + 1):
        if fill_matches_expected(worksheet.cell(row, column), expected_prefix):
            return True
    return False


def unreadable_report(path: Path, freshness_days: int, exc: BaseException, zip_testzip: Any) -> dict[str, Any]:
    findings = [
        make_finding(
            "workbook-zip",
            "critical",
            "high",
            "The workbook is not a valid readable XLSX ZIP archive.",
            str(exc),
            "Stop publication and restore the last valid workbook.",
        )
    ]
    verdict = verdict_for(findings)
    return {
        "review_version": "1.2",
        "workbook": str(path),
        "reviewed_at": datetime.now().astimezone().isoformat(),
        "freshness_days": freshness_days,
        "verdict": verdict,
        "sheets": [],
        "sheet_dimensions": {},
        "zip_testzip": zip_testzip if zip_testzip is not None else f"error: {exc}",
        "formula_error_count": 0,
        "stale_date_count": 0,
        "source_date_hits": [],
        "findings": findings,
        "checks": {
            "openpyxl_reopen": False,
            "zip_integrity": False,
            "formula_error_tokens": False,
            "cost_formula_documentation": {
                "openrouter": False,
                "log": False,
                "sample": False,
                "empirical_derivation": False,
            },
            "render_check": "not_run_by_python_helper",
            "semantic_conformance": verdict,
        },
    }


def review(path: Path, freshness_days: int) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []

    zip_testzip: Any = None
    try:
        with zipfile.ZipFile(path) as archive:
            zip_testzip = archive.testzip()
    except (OSError, zipfile.BadZipFile, zlib.error) as exc:
        zip_testzip = f"error: {exc}"
        findings.append(
            make_finding(
                "workbook-zip",
                "critical",
                "high",
                "The workbook is not a valid readable XLSX ZIP archive.",
                str(exc),
                "Stop publication and restore the last valid workbook.",
            )
        )
    else:
        if zip_testzip is not None:
            findings.append(
                make_finding(
                    "workbook-zip",
                    "critical",
                    "high",
                    "The workbook is not a valid readable XLSX ZIP archive.",
                    str(zip_testzip),
                    "Stop publication and restore the last valid workbook.",
                )
            )

    try:
        workbook = openpyxl.load_workbook(path, data_only=False)
        values = openpyxl.load_workbook(path, data_only=True)
    except (
        OSError,
        zipfile.BadZipFile,
        InvalidFileException,
        KeyError,
        ValueError,
        EOFError,
        ParseError,
        SyntaxError,
    ) as exc:
        return unreadable_report(path, freshness_days, exc, zip_testzip)

    all_text, by_sheet = text_inventory(workbook)
    today = date.today()

    missing_sheets = sorted(REQUIRED_SHEETS.difference(workbook.sheetnames))
    if missing_sheets:
        findings.append(
            make_finding(
                "required-sheets",
                "high",
                "high",
                "The consolidated comparison sheet is missing.",
                missing_sheets,
                "Restore or explicitly migrate the missing sheet before refresh.",
            )
        )

    forbidden_sheets = sorted(FORBIDDEN_LEGACY_SHEETS.intersection(workbook.sheetnames))
    if forbidden_sheets:
        findings.append(
            make_finding(
                "forbidden-legacy-sheets",
                "high",
                "high",
                "Legacy provider/model sheets that are no longer part of the workbook are still present.",
                forbidden_sheets,
                "Remove the legacy sheets; keep only the consolidated comparison, the local bench sheet, and provenance.",
            )
        )

    compare = workbook["Vergleich Marktplätze"] if "Vergleich Marktplätze" in workbook.sheetnames else None
    missing_columns: list[str] = list(REQUIRED_COLUMNS)
    legacy_columns: list[str] = []
    stale_dates: list[dict[str, Any]] = []
    retrieval_hits: list[dict[str, Any]] = []
    missing_retrieval: list[dict[str, Any]] = []
    pareto_invalid: list[dict[str, Any]] = []
    pareto_fill_mismatches: list[dict[str, Any]] = []
    pareto_free_evidence: list[dict[str, Any]] = []

    if compare is not None:
        header_map: dict[str, tuple[int, str]] = {}
        for column in range(1, compare.max_column + 1):
            header_value = compare.cell(HEADER_ROW, column).value
            if isinstance(header_value, str) and header_value.strip():
                trimmed = header_value.strip()
                header_map.setdefault(trimmed.lower(), (column, trimmed))

        missing_columns = [name for name in REQUIRED_COLUMNS if name.lower() not in header_map]
        if missing_columns:
            findings.append(
                make_finding(
                    "required-columns",
                    "high",
                    "high",
                    "Required columns are missing from the comparison header row.",
                    missing_columns,
                    "Restore the missing columns in header row 4 with the documented names.",
                )
            )

        legacy_columns = [
            original
            for lowered, (_, original) in header_map.items()
            if any(token in lowered for token in LEGACY_COLUMN_TOKENS)
        ]
        if legacy_columns:
            findings.append(
                make_finding(
                    "legacy-columns",
                    "high",
                    "high",
                    "Legacy benchmark columns outside the AA-Intelligence scope are present in the comparison.",
                    legacy_columns,
                    "Remove legacy coding/agentic columns from the active comparison table.",
                )
            )

        retrieval_columns = {
            name: header_map[name.lower()][0] for name in RETRIEVAL_COLUMNS if name.lower() in header_map
        }
        pareto_column = header_map["pareto"][0] if "pareto" in header_map else None
        aa_intel_column = header_map["aa intelligence"][0] if "aa intelligence" in header_map else None
        aa_slug_column = header_map["aa slug / id"][0] if "aa slug / id" in header_map else None
        or_id_column = header_map["openrouter model id"][0] if "openrouter model id" in header_map else None
        or_input_column = header_map["openrouter input $/1m"][0] if "openrouter input $/1m" in header_map else None
        or_output_column = header_map["openrouter output $/1m"][0] if "openrouter output $/1m" in header_map else None

        for row_index in range(HEADER_ROW + 1, compare.max_row + 1):
            row_has_value = False
            for column in range(1, compare.max_column + 1):
                cell_value = compare.cell(row_index, column).value
                if has_cell_value(cell_value):
                    row_has_value = True
                    break
            if not row_has_value:
                continue

            aa_data_present = (
                aa_intel_column is not None and is_number(compare.cell(row_index, aa_intel_column).value)
            ) or (aa_slug_column is not None and has_cell_value(compare.cell(row_index, aa_slug_column).value))
            or_data_present = (
                (or_id_column is not None and has_cell_value(compare.cell(row_index, or_id_column).value))
                or (or_input_column is not None and is_number(compare.cell(row_index, or_input_column).value))
                or (or_output_column is not None and is_number(compare.cell(row_index, or_output_column).value))
            )

            for column_name, column_index in retrieval_columns.items():
                if column_name == "AA retrieved" and not aa_data_present:
                    continue
                if column_name == "OR retrieved" and not or_data_present:
                    continue
                cell = compare.cell(row_index, column_index)
                parsed = retrieval_date(cell.value)
                if parsed is None:
                    missing_retrieval.append(
                        {
                            "sheet": compare.title,
                            "cell": cell.coordinate,
                            "column": column_name,
                            "value": str(cell.value) if cell.value is not None else None,
                        }
                    )
                    continue
                hit: dict[str, Any] = {
                    "text": cell.value.isoformat() if isinstance(cell.value, (date, datetime)) else str(cell.value),
                    "date": parsed.isoformat(),
                    "sheet": compare.title,
                    "cell": cell.coordinate,
                    "column": column_name,
                }
                age = (today - parsed).days
                hit["age_days"] = str(age)
                retrieval_hits.append(hit)
                if age > freshness_days:
                    stale_dates.append(hit)

            if pareto_column is not None:
                pareto_cell = compare.cell(row_index, pareto_column)
                raw_value = pareto_cell.value
                normalized = (
                    raw_value.strip()
                    if isinstance(raw_value, str)
                    else ""
                    if raw_value is None
                    else str(raw_value).strip()
                )
                if normalized == "":
                    continue
                if normalized not in PARETO_FILLS:
                    pareto_invalid.append(
                        {
                            "sheet": compare.title,
                            "cell": pareto_cell.coordinate,
                            "value": normalized,
                        }
                    )
                    continue
                if normalized == PARETO_JA_FREE:
                    pareto_free_evidence.append(
                        {"sheet": compare.title, "cell": pareto_cell.coordinate, "value": normalized}
                    )
                expected_fill = PARETO_FILLS[normalized]
                if not row_fill_matches(compare, row_index, expected_fill):
                    pareto_fill_mismatches.append(
                        {
                            "sheet": compare.title,
                            "cell": pareto_cell.coordinate,
                            "value": normalized,
                            "expected_fill_prefix": expected_fill,
                            "actual_rgb": cell_fill_rgb(pareto_cell),
                        }
                    )

    if stale_dates:
        findings.append(
            make_finding(
                "freshness",
                "high",
                "high",
                "Retrieval dates in the AA/OR retrieval columns are older than the configured freshness window.",
                stale_dates[:20],
                "Refresh the stale retrieval values; release dates are not freshness evidence.",
            )
        )

    if missing_retrieval:
        findings.append(
            make_finding(
                "retrieval-missing",
                "medium",
                "high",
                "Data rows are missing a parseable AA/OR retrieval date.",
                missing_retrieval[:20],
                "Fill AA retrieved and OR retrieved with the actual retrieval date for every data row.",
            )
        )

    if pareto_invalid:
        findings.append(
            make_finding(
                "pareto-value",
                "high",
                "high",
                "Pareto values outside JA, JA (Free), and empty were found.",
                pareto_invalid[:20],
                "Use only JA, JA (Free), or an empty Pareto cell.",
            )
        )

    if len(pareto_free_evidence) > 1:
        findings.append(
            make_finding(
                "pareto-free-count",
                "high",
                "high",
                "More than one row is marked JA (Free) on the Pareto frontier.",
                pareto_free_evidence,
                "Keep at most one JA (Free) marker.",
            )
        )

    if pareto_fill_mismatches:
        findings.append(
            make_finding(
                "pareto-fill",
                "medium",
                "medium",
                "Marked Pareto rows do not carry the expected fill colour.",
                pareto_fill_mismatches[:20],
                "Apply the green E2F0D9 fill for JA and the light-blue DDEBF7 fill for JA (Free).",
            )
        )

    local_text = "\n".join(by_sheet.get("whichllm - local Bench", []))
    if not any(marker in local_text.lower() for marker in LOCAL_INVENTORY_MARKERS):
        findings.append(
            make_finding(
                "local-lmstudio",
                "high",
                "high",
                "The workbook has no explicit evidence of the standalone LM Studio main-model inventory.",
                list(LOCAL_INVENTORY_MARKERS),
                "Integrate the reconciled LM Studio candidate list and exact local identities; a whichllm hardware/recommendation sheet is insufficient.",
            )
        )

    magic_formula_cells: list[dict[str, str]] = []
    formula_errors: list[str] = []
    for worksheet in workbook.worksheets:
        value_ws = values[worksheet.title]
        for row in worksheet.iter_rows():
            for cell in row:
                value = cell.value
                if isinstance(value, str) and value.startswith("="):
                    if re.search(r"(?:\*\s*10(?![0-9.])|(?<![A-Za-z0-9.])10\s*\*)", value):
                        magic_formula_cells.append(
                            {"sheet": worksheet.title, "cell": cell.coordinate, "formula": value}
                        )
                    cached = value_ws[cell.coordinate].value
                    if isinstance(cached, str) and cached in ERROR_TOKENS:
                        formula_errors.append(f"{worksheet.title}!{cell.coordinate}")
                elif isinstance(value, str) and value in ERROR_TOKENS:
                    formula_errors.append(f"{worksheet.title}!{cell.coordinate}")
    cost_method_evidence = {
        "openrouter": "openrouter" in all_text,
        "log": "log" in all_text or "logging" in all_text,
        "sample": "sample" in all_text or "stichprobe" in all_text,
        "empirical_derivation": any(term in all_text for term in ("empir", "herleitung", "derivation", "ableitung")),
    }
    if magic_formula_cells and not all(cost_method_evidence.values()):
        findings.append(
            make_finding(
                "cost-magic-number",
                "medium",
                "high",
                "Cost formulas contain a fixed cache multiplier whose empirical derivation is not documented in the workbook.",
                {"formula_cells": magic_formula_cells[:30], "documentation_markers": cost_method_evidence},
                "Document the OpenRouter-log period, sample size, task mix, derivation, units, outlier handling, and refresh rule; retain the formula only if the derivation is reproducible.",
            )
        )
    if formula_errors:
        findings.append(
            make_finding(
                "formula-errors",
                "critical",
                "high",
                "Formula error tokens were found.",
                formula_errors,
                "Repair formulas and rerun reopen/recalculation gates before publication.",
            )
        )

    snapshot_evidence = {
        "aa_api_endpoint": "api/v2/language/models" in all_text,
        "content_hash": "sha-256" in all_text or "sha256" in all_text,
        "snapshot_marker": "snapshot" in all_text,
    }
    if not all(snapshot_evidence.values()):
        findings.append(
            make_finding(
                "aa-snapshot",
                "medium",
                "high",
                "AA API endpoint and content-hash metadata are not both visible in the workbook.",
                snapshot_evidence,
                "Record the API URL, retrieval time, index version, row count, and content hash in provenance.",
            )
        )

    verdict = verdict_for(findings)

    return {
        "review_version": "1.2",
        "workbook": str(path),
        "reviewed_at": datetime.now().astimezone().isoformat(),
        "freshness_days": freshness_days,
        "verdict": verdict,
        "sheets": workbook.sheetnames,
        "sheet_dimensions": {
            worksheet.title: {"rows": worksheet.max_row, "columns": worksheet.max_column}
            for worksheet in workbook.worksheets
        },
        "zip_testzip": zip_testzip,
        "formula_error_count": len(formula_errors),
        "stale_date_count": len(stale_dates),
        "source_date_hits": retrieval_hits,
        "findings": findings,
        "checks": {
            "openpyxl_reopen": True,
            "zip_integrity": zip_testzip is None,
            "formula_error_tokens": not formula_errors,
            "cost_formula_documentation": cost_method_evidence,
            "required_columns": not missing_columns,
            "forbidden_legacy_sheets": not forbidden_sheets,
            "legacy_columns": not legacy_columns,
            "pareto_values": not pareto_invalid and len(pareto_free_evidence) <= 1,
            "retrieval_dates": not stale_dates and not missing_retrieval,
            "render_check": "not_run_by_python_helper",
            "semantic_conformance": verdict,
        },
    }


def main() -> None:
    args = parse_args()
    report = review(args.workbook, args.freshness_days)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {"verdict": report["verdict"], "findings": len(report["findings"]), "report": str(args.report)},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
