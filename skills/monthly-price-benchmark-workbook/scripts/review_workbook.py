from __future__ import annotations

import argparse
import json
import re
import zipfile
from datetime import date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import openpyxl

if TYPE_CHECKING:
    from collections.abc import Iterator


ERROR_TOKENS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!"}
DATE_PATTERNS = (
    re.compile(r"(?P<day>\d{2})\.(?P<month>\d{2})\.(?P<year>20\d{2})"),
    re.compile(r"(?P<year>20\d{2})-(?P<month>\d{2})-(?P<day>\d{2})"),
)
REQUIRED_SHEETS = {"Vergleich Marktplätze"}
RECOMMENDED_TERMS = {
    "provider_model_id": ("model id", "provider model", "permaslug", "provider-id"),
    "benchmark_source": ("benchmark source", "benchmark_source"),
    "transport_source": ("transport source", "transport_source"),
    "retrieval_date": ("retrieved", "retrieval", "abruf", "as_of", "as of"),
    "status": ("status", "unverified", "stale", "not updated"),
    "math": ("math-500", "aime", "gpqa"),
    "local_identity": ("lm studio", "gguf", "quant", "local model", "model-list.json"),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only conformance review for the monthly price/benchmark workbook."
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


def review(path: Path, freshness_days: int) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    workbook = openpyxl.load_workbook(path, data_only=False)
    values = openpyxl.load_workbook(path, data_only=True)
    all_text, by_sheet = text_inventory(workbook)
    dates = date_hits(all_text)
    today = date.today()
    stale_dates = []
    for hit in dates:
        parsed = date.fromisoformat(hit["date"])
        age = (today - parsed).days
        hit["age_days"] = str(age)
        if age > freshness_days:
            stale_dates.append(hit)

    try:
        with zipfile.ZipFile(path) as archive:
            zip_testzip = archive.testzip()
    except (OSError, zipfile.BadZipFile) as exc:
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

    if stale_dates:
        findings.append(
            make_finding(
                "freshness",
                "high",
                "high",
                "The workbook contains dated source sections older than the configured freshness window.",
                stale_dates[:20],
                "Refresh each stale provider section and retain an explicit as-of/retrieval field.",
            )
        )

    compare = workbook["Vergleich Marktplätze"] if "Vergleich Marktplätze" in workbook.sheetnames else None
    compare_headers: list[str] = []
    compare_header_text = ""
    if compare is not None:
        for row in compare.iter_rows(min_row=1, max_row=min(compare.max_row, 12)):
            for cell in row:
                if isinstance(cell.value, str):
                    compare_headers.append(cell.value.strip().lower())
        compare_header_text = " ".join(compare_headers)
        has_excluded_block = any(
            isinstance(compare.cell(2, column).value, str)
            and any(word in compare.cell(2, column).value.lower() for word in ("openai", "opencode zen"))
            for column in range(1, min(compare.max_column, 30) + 1)
        )
        if has_excluded_block:
            findings.append(
                make_finding(
                    "scope-provider-block",
                    "medium",
                    "high",
                    "The comparison contains an OpenAI or OpenCode Zen provider block although the target evaluation is OpenRouter-only.",
                    [
                        compare.cell(2, column).coordinate
                        for column in range(1, min(compare.max_column, 30) + 1)
                        if isinstance(compare.cell(2, column).value, str)
                        and any(word in compare.cell(2, column).value.lower() for word in ("openai", "opencode zen"))
                    ],
                    "Keep excluded providers out of the active comparison.",
                )
            )

    missing_fields: dict[str, list[str]] = {}
    for field, terms in RECOMMENDED_TERMS.items():
        matches = [term for term in terms if term in all_text]
        if not matches:
            missing_fields[field] = list(terms)
    central_id_terms = RECOMMENDED_TERMS["provider_model_id"]
    if not any(term in compare_header_text for term in central_id_terms):
        findings.append(
            make_finding(
                "identity-columns",
                "high",
                "high",
                "No explicit provider model-ID/permaslug field was found in the central comparison headers.",
                list(central_id_terms),
                "Add exact provider IDs to the central model grain; do not rely on display names or free-form match notes.",
            )
        )
    central_provenance_missing = {
        key: list(RECOMMENDED_TERMS[key])
        for key in ("benchmark_source", "transport_source")
        if not any(term in compare_header_text for term in RECOMMENDED_TERMS[key])
    }
    if central_provenance_missing:
        findings.append(
            make_finding(
                "benchmark-provenance",
                "high",
                "high",
                "Separate benchmark-source and transport-source fields are missing from the central comparison headers.",
                central_provenance_missing,
                "Add source, transport, as-of/version, fallback level, and snapshot metadata as explicit columns or source records.",
            )
        )
    if not any(term in compare_header_text for term in RECOMMENDED_TERMS["retrieval_date"]):
        findings.append(
            make_finding(
                "retrieval-metadata",
                "medium",
                "high",
                "Per-source retrieval/as-of metadata is not explicit enough for a recurring update.",
                list(RECOMMENDED_TERMS["retrieval_date"]),
                "Store retrieval time and source as-of/version for every provider section.",
            )
        )

    local_text = "\n".join(by_sheet.get("whichllm - local Bench", []))
    local_inventory_markers = ("lm studio", "model-list.json", "gguf-liste", "installed", "inventory")
    if not any(marker in local_text.lower() for marker in local_inventory_markers):
        findings.append(
            make_finding(
                "local-lmstudio",
                "high",
                "high",
                "The workbook has no explicit evidence of the standalone LM Studio main-model inventory.",
                list(local_inventory_markers),
                "Integrate the reconciled LM Studio candidate list and exact local identities; a whichllm hardware/recommendation sheet is insufficient.",
            )
        )

    if "math" in missing_fields or not any(term in " ".join(compare_headers) for term in ("math-500", "aime", "gpqa")):
        findings.append(
            make_finding(
                "math-fields",
                "high",
                "high",
                "The central comparison has no dedicated MATH-500/AIME/GPQA benchmark fields.",
                [header for header in compare_headers if "math" in header or "knowledge" in header],
                "Add separate exact benchmark columns and provenance; keep legacy math/knowledge material historical or out of scope.",
            )
        )

    knowledge_headers = [header for header in compare_headers if "knowledge" in header]
    if knowledge_headers:
        findings.append(
            make_finding(
                "knowledge-scope",
                "medium",
                "high",
                "Knowledge scoring remains in the central benchmark header even though Knowledge indices are out of scope.",
                knowledge_headers,
                "Remove it from the active ranking or label it strictly historical/out of scope.",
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
                    if re.search(r"(?:\*\s*10|10\s*\*)", value):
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

    critical = any(item["severity"] == "critical" for item in findings)
    high = any(item["severity"] == "high" for item in findings)
    if critical:
        verdict = "non-conformant / blocked"
    elif high:
        verdict = "needs revision"
    elif findings:
        verdict = "partially conformant"
    else:
        verdict = "conformant"

    return {
        "review_version": "1.1",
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
        "source_date_hits": dates,
        "findings": findings,
        "checks": {
            "openpyxl_reopen": True,
            "zip_integrity": zip_testzip is None,
            "formula_error_tokens": not formula_errors,
            "cost_formula_documentation": cost_method_evidence,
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
