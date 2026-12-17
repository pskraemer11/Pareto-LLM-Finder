"""Sheet-rebuild and formatting tests for automation/refresh_workbook.py.

Small in-memory workbooks only: no LibreOffice recalculation, no files.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import openpyxl
import pytest
from openpyxl.worksheet.worksheet import Worksheet

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))

import refresh_workbook

RUN_DATE_VALUE = "2026-12-17"
COMPARISON_SHEET = "Vergleich Marktpl\u00e4tze"
COST_SHEET = "Kostenprofil OpenRouter"

COMPARISON_HEADERS = [
    "Model / Variante",
    "Modellidentit\u00e4t",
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
]

TASK_FORMULA = "=E5*0.001+F5*0.002"


def _add_comparison_header(ws: Worksheet) -> None:
    for col, header in enumerate(COMPARISON_HEADERS, 1):
        ws.cell(4, col, header)


def _border_styles(cell: Any) -> tuple[str | None, str | None, str | None, str | None]:
    border = cell.border
    return (border.left.style, border.right.style, border.top.style, border.bottom.style)


def test_rebuild_sources_sheet_replaces_sheet_and_records_provenance(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(refresh_workbook, "RUN_DATE", RUN_DATE_VALUE)
    wb = openpyxl.Workbook()
    ws_old = wb.active
    assert ws_old is not None
    ws_old.title = "Datenquellen"
    ws_old["A1"] = "alter Bestand"

    hash_a = "a" * 64
    hash_b = "b" * 64
    hash_c = "c" * 64
    records: list[dict[str, Any]] = [
        {
            "source_id": "aa-intelligence",
            "source": "Artificial Analysis",
            "url_or_path": "https://example.invalid/aa",
            "retrieved_or_as_of": "2026-12-17T10:00:00+00:00",
            "records": 210,
            "sha256": hash_a,
            "status": "ok",
            "notes": "Snapshot geprueft",
        },
        {
            "source_id": "or-models",
            "source": "OpenRouter",
            "url_or_path": "https://example.invalid/or",
            "retrieved_or_as_of": "2026-12-17",
            "records": 180,
            "sha256": hash_b,
            "status": "ok",
            "notes": "Katalogabruf",
        },
        {
            "source_id": "or-profile",
            "source": "Token profile",
            "url_or_path": "data/profile.json",
            "retrieved_or_as_of": "2026-12-10",
            "records": 12,
            "sha256": hash_c,
            "status": "partial",
            "notes": "Explorer-Profil",
        },
    ]
    local_status = "Lokale Inventur nicht aktualisiert."

    refresh_workbook.rebuild_sources_sheet(wb, records, local_status)

    assert wb.sheetnames.count("Datenquellen") == 1
    ws = wb["Datenquellen"]
    assert ws["A1"].value == f"Datenquellen und Provenienz, Stand {RUN_DATE_VALUE}"
    assert ws["A1"].value != "alter Bestand"
    assert [ws.cell(5, col).value for col in range(1, 9)] == [
        "Source ID",
        "Source / artifact",
        "URL / path",
        "Retrieved / as_of",
        "Records",
        "SHA-256",
        "Status",
        "Notes",
    ]

    keys = ("source_id", "source", "url_or_path", "retrieved_or_as_of", "records", "sha256", "status", "notes")
    for offset, record in enumerate(records):
        row = 6 + offset
        assert [ws.cell(row, col).value for col in range(1, 9)] == [record[key] for key in keys]

    local_row = 6 + len(records)
    assert ws.cell(local_row, 1).value == "lmstudio"
    assert ws.cell(local_row, 2).value == "LM Studio inventory"
    assert ws.cell(local_row, 4).value == RUN_DATE_VALUE
    assert ws.cell(local_row, 5).value is None
    assert ws.cell(local_row, 6).value is None
    assert ws.cell(local_row, 7).value == "not updated"
    assert ws.cell(local_row, 8).value == local_status
    assert ws.freeze_panes == "A6"
    assert ws.auto_filter.ref == f"A5:H{local_row}"


def test_rebuild_lmstudio_status_sets_not_updated_and_retains_local_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(refresh_workbook, "RUN_DATE", RUN_DATE_VALUE)
    wb = openpyxl.Workbook()
    ws_old = wb.active
    assert ws_old is not None
    ws_old.title = "LM Studio Status"
    ws_old["A1"] = "alter Status"

    ws_local = wb.create_sheet("whichllm - local Bench")
    ws_local["A12"] = "Model"
    ws_local["B12"] = "Context"
    ws_local["A13"] = "local-model-1"
    ws_local["B13"] = 8192
    ws_local["C13"] = "Q4_K_M"
    before = (
        ws_local["A12"].value,
        ws_local["B12"].value,
        ws_local["A13"].value,
        ws_local["B13"].value,
        ws_local["C13"].value,
    )

    status_text = "Keine aktuelle lokale Inventur; Bestand bleibt unver\u00e4ndert."
    refresh_workbook.rebuild_lmstudio_status(wb, status_text)

    assert wb.sheetnames.count("LM Studio Status") == 1
    ws = wb["LM Studio Status"]
    assert ws["A1"].value == f"LM Studio-Bestand \u2013 Aktualisierungsstatus {RUN_DATE_VALUE}"
    assert ws["A1"].value != "alter Status"
    assert ws["A3"].value == status_text
    assert [ws.cell(5, col).value for col in range(1, 6)] == [
        "Pr\u00fcfpunkt",
        "Status",
        "Pfad / Endpoint",
        "Ergebnis",
        "Konsequenz",
    ]
    assert [ws.cell(row, 1).value for row in (6, 7, 8)] == ["model-list.json", "gguf-liste.txt", "LM Studio API"]
    assert [ws.cell(row, 2).value for row in (6, 7, 8)] == ["not updated"] * 3
    assert [ws.cell(row, 5).value for row in (6, 7, 8)] == [
        "Vorheriger Workbook-Bestand bleibt unver\u00e4ndert",
        "Keine neue Reconciliation",
        "Lokaler Bereich erh\u00e4lt PARTIAL_SUCCESS",
    ]

    after = (
        ws_local["A12"].value,
        ws_local["B12"].value,
        ws_local["A13"].value,
        ws_local["B13"].value,
        ws_local["C13"].value,
    )
    assert after == before
    assert wb["whichllm - local Bench"] is ws_local


def _build_comparison_workbook() -> tuple[openpyxl.Workbook, Worksheet]:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = COMPARISON_SHEET
    _add_comparison_header(ws)
    ws["A1"] = "sentinel-title"
    ws["A5"] = "Example Model"
    ws["B5"] = "examplemodel"
    ws["C5"] = "Example Creator"
    ws["D5"] = 57.0
    ws["E5"] = 0.0004
    ws["F5"] = 0.02
    ws["G5"] = 1.25
    ws["H5"] = 0.0
    ws["I5"] = TASK_FORMULA
    ws["J5"] = "JA"
    ws["S5"] = datetime(2026, 12, 1)
    ws["T5"] = datetime(2026, 12, 2)
    ws["U5"] = datetime(2025, 5, 1)
    ws["V5"] = "matched"
    ws["W5"] = "note text"
    ws["A100"] = "keep-me"
    ws.auto_filter.ref = "A4:W5"
    return wb, ws


def test_format_workbook_tables_preserves_formulas_and_formats_values() -> None:
    wb, ws = _build_comparison_workbook()

    cost_ws = wb.create_sheet(COST_SHEET)
    cost_headers = [
        "Profil",
        "Aufgaben",
        "Aufgabenanteil",
        "Kostenanteil",
        "Uncached Input je Aufgabe",
        "Cache je Aufgabe",
        "Output je Aufgabe",
        "Ist-Kosten je Aufgabe",
        "Ist-Kosten gesamt",
        "Cache-Adjustment gesamt",
    ]
    for col, header in enumerate(cost_headers, 1):
        cost_ws.cell(7, col, header)
    cost_ws["A8"] = "Ohne Cache"
    cost_ws["B8"] = 445
    cost_ws["C8"] = 0.42
    cost_ws["D8"] = 0.30
    cost_ws["E8"] = 1031.0
    cost_ws["F8"] = 0.0
    cost_ws["G8"] = 489.0
    cost_ws["H8"] = 0.0000123
    cost_ws["I8"] = 116.15
    cost_ws["J8"] = 0.001
    cost_ws["A9"] = "Mit Cache"
    cost_ws["C9"] = 0.58
    cost_ws["D9"] = 0.70
    cost_ws.auto_filter.ref = "A7:J9"

    refresh_workbook.format_workbook_tables(wb)

    # The formula text itself is never rewritten; only its number format is set.
    assert ws["I5"].value == TASK_FORMULA
    assert ws["A5"].value == "Example Model"
    assert ws["W5"].value == "note text"
    assert ws["A1"].value == "sentinel-title"
    assert ws["A100"].value == "keep-me"

    assert ws["D5"].number_format == "#,##0.0"
    assert ws["E5"].number_format == refresh_workbook.currency_number_format(0.0004)
    assert "0.000000" in ws["E5"].number_format
    assert ws["F5"].number_format == refresh_workbook.currency_number_format(0.02)
    assert "#,##0.000" in ws["F5"].number_format
    assert ws["G5"].number_format == refresh_workbook.currency_number_format(1.25)
    assert "#,##0.00" in ws["G5"].number_format
    assert ws["H5"].number_format == refresh_workbook.currency_number_format(0.0)
    assert ws["I5"].number_format == refresh_workbook.currency_number_format(1.25)

    assert ws["S5"].number_format == "YYYY-MM-DD"
    assert ws["T5"].number_format == "YYYY-MM-DD"
    assert ws["U5"].number_format == "YYYY-MM-DD"

    assert _border_styles(ws["E4"]) == ("thin", "thin", "thin", "thin")
    assert _border_styles(ws["E5"]) == ("thin", "thin", "thin", "thin")
    assert _border_styles(cost_ws["C8"]) == ("thin", "thin", "thin", "thin")

    assert cost_ws["C8"].number_format == "0.0%"
    assert cost_ws["C9"].number_format == "0.0%"
    assert cost_ws["D8"].number_format == "0.0%"
    assert cost_ws["E8"].number_format == "#,##0.0"
    assert cost_ws["H8"].number_format == refresh_workbook.currency_number_format(0.0000123)
    assert cost_ws["C8"].value == 0.42


def test_format_workbook_tables_uses_cached_value_for_formula_format() -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = COMPARISON_SHEET
    _add_comparison_header(ws)
    ws["I5"] = "=E5*0.001"
    ws["I6"] = "=E6*0.001"
    ws["I7"] = "=E7*0.001"
    ws["I8"] = "=E8*0.001"
    ws.auto_filter.ref = "A4:W8"

    cached_wb = openpyxl.Workbook()
    cached_ws = cached_wb.active
    assert cached_ws is not None
    cached_ws.title = COMPARISON_SHEET
    cached_ws["I5"] = 0.000123
    cached_ws["I6"] = 0.02
    cached_ws["I7"] = "kein Zahlenwert"
    # I8 intentionally has no cached value.

    refresh_workbook.format_workbook_tables(wb, cached_values=cached_wb)

    assert ws["I5"].value == "=E5*0.001"
    assert ws["I6"].value == "=E6*0.001"
    assert ws["I7"].value == "=E7*0.001"
    assert ws["I8"].value == "=E8*0.001"
    assert ws["I5"].number_format == refresh_workbook.currency_number_format(0.000123)
    assert "0.000000" in ws["I5"].number_format
    assert ws["I6"].number_format == refresh_workbook.currency_number_format(0.02)
    assert "#,##0.000" in ws["I6"].number_format
    assert ws["I5"].number_format != ws["I6"].number_format
    assert ws["I7"].number_format == "General"
    assert ws["I8"].number_format == refresh_workbook.currency_number_format(1.25)

    # Without any cached workbook the same formula falls back to the
    # two-decimal USD format, so the choice above follows the cached
    # value rather than the formula text.
    wb_plain = openpyxl.Workbook()
    ws_plain = wb_plain.active
    assert ws_plain is not None
    ws_plain.title = COMPARISON_SHEET
    _add_comparison_header(ws_plain)
    ws_plain["I5"] = "=E5*0.001"
    ws_plain.auto_filter.ref = "A4:W5"
    refresh_workbook.format_workbook_tables(wb_plain)
    assert ws_plain["I5"].number_format == refresh_workbook.currency_number_format(1.25)
    assert ws_plain["I5"].number_format != ws["I5"].number_format


def test_format_workbook_tables_skips_missing_sheets_without_error() -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Nur Vorlage"
    ws["A1"] = 123.5
    ws["B1"] = "text-wert"

    refresh_workbook.format_workbook_tables(wb)

    assert ws["A1"].value == 123.5
    assert ws["B1"].value == "text-wert"
    assert wb.sheetnames == ["Nur Vorlage"]
