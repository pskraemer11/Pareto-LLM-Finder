"""Comparison-table and weighted-task-cost tests for automation/refresh_workbook.py.

In-memory workbooks only (openpyxl); no filesystem or network access.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import openpyxl
import pytest
from openpyxl.worksheet.worksheet import Worksheet

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))

from refresh_workbook import OR_MODELS_URL, price_values, rebuild_comparison_v2, weighted_formula, weighted_task_cost

AA_META = {"retrieved_at_utc": "2026-12-14T19:22:09+00:00"}
OR_META = {"retrieved_at_utc": "2026-12-14T19:25:00+00:00"}

EXPECTED_HEADERS = [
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
]


def _aa_row(slug: str, name: str, intelligence: float) -> dict[str, Any]:
    return {
        "slug": slug,
        "name": name,
        "model_creator": {"name": "Vendor"},
        "evaluations": {"artificial_analysis_intelligence_index": intelligence},
        "release_date": "2026-01-15",
    }


def _or_model(
    tail: str,
    name: str,
    prompt: str,
    completion: str,
    cache_read: str | None = None,
    cache_write: str | None = None,
) -> dict[str, Any]:
    pricing: dict[str, Any] = {"prompt": prompt, "completion": completion}
    if cache_read is not None:
        pricing["input_cache_read"] = cache_read
    if cache_write is not None:
        pricing["input_cache_write"] = cache_write
    return {
        "id": f"vendor/{tail}",
        "canonical_slug": f"vendor/{tail}",
        "name": name,
        "context_length": 131072,
        "created": "2026-02-02",
        "pricing": pricing,
    }


def _comparison_workbook() -> openpyxl.Workbook:
    wb = openpyxl.Workbook()
    source = wb.active
    assert source is not None
    source.title = "Vergleich Marktplätze"
    profile = wb.create_sheet("Kostenprofil OpenRouter")
    profile["C8"] = 0.5
    profile["C9"] = 0.5
    profile["E8"] = 100.0
    profile["F8"] = 0.0
    profile["G8"] = 20.0
    profile["E9"] = 100.0
    profile["F9"] = 10.0
    profile["G9"] = 20.0
    return wb


def _row_number(ws: Worksheet, model_name: str) -> int:
    for row in ws.iter_rows(min_row=5, max_col=1):
        if row[0].value == model_name:
            row_number = row[0].row
            assert row_number is not None
            return row_number
    raise AssertionError(f"model row not found: {model_name}")


def _fill_rgb(ws: Worksheet, row: int, col: int) -> str:
    return str(ws.cell(row, col).fill.fgColor.rgb)


def test_rebuild_comparison_builds_intelligence_only_rows() -> None:
    wb = _comparison_workbook()
    aa_rows = [
        _aa_row("lonely-aa-model", "Lonely Aa Model", 30.0),
        _aa_row("matched-model", "Matched Model", 45.0),
    ]
    or_models = [
        _or_model("matched-model", "Matched Model", "0.000001", "0.000002", "0.0000005", "0.000001"),
        _or_model("oronly-model", "Oronly Model", "0.000003", "0.000004", "0.000001", "0.000002"),
    ]

    stats = rebuild_comparison_v2(wb, aa_rows, AA_META, or_models, OR_META)
    ws = wb["Vergleich Marktplätze"]

    headers = [ws.cell(4, col).value for col in range(1, 24)]
    assert headers == EXPECTED_HEADERS
    assert len(headers) == 23
    assert headers[3] == "AA Intelligence"
    assert headers[8] == "OpenRouter Kosten / Aufgabe"
    assert headers[9] == "Pareto"
    assert headers[16] == "Benchmark source"
    assert headers[17] == "Price source"
    assert headers[18] == "AA retrieved"
    assert headers[19] == "OR retrieved"
    assert all("coding" not in str(header).lower() for header in headers)
    assert all("agentic" not in str(header).lower() for header in headers)

    aa_only = _row_number(ws, "Lonely Aa Model")
    assert ws.cell(aa_only, 4).value == 30.0
    assert ws.cell(aa_only, 3).value == "Vendor"
    assert [ws.cell(aa_only, col).value for col in range(5, 9)] == [None, None, None, None]
    assert str(ws.cell(aa_only, 9).value).startswith(f"=IF(COUNTA(E{aa_only}:H{aa_only})>0,")
    assert ws.cell(aa_only, 11).value == "lonely-aa-model"
    assert ws.cell(aa_only, 12).value is None
    assert ws.cell(aa_only, 16).value == "AA only; no OpenRouter identity match"
    assert ws.cell(aa_only, 17).value == "artificial-analysis"
    assert ws.cell(aa_only, 18).value == "unverified: no OpenRouter price match"
    assert ws.cell(aa_only, 19).value == AA_META["retrieved_at_utc"]
    assert ws.cell(aa_only, 20).value is None
    assert ws.cell(aa_only, 22).value == "AA benchmark only"
    assert ws.cell(aa_only, 10).value is None

    matched = _row_number(ws, "Matched Model")
    assert ws.cell(matched, 2).value == "matched@unspecified"
    assert ws.cell(matched, 4).value == 45.0
    assert ws.cell(matched, 5).value == pytest.approx(1.0)
    assert ws.cell(matched, 6).value == pytest.approx(2.0)
    assert ws.cell(matched, 7).value == pytest.approx(0.5)
    assert ws.cell(matched, 8).value == pytest.approx(1.0)
    assert str(ws.cell(matched, 9).value).startswith(f"=IF(COUNTA(E{matched}:H{matched})>0,")
    assert "Kostenprofil OpenRouter" in str(ws.cell(matched, 9).value)
    assert ws.cell(matched, 11).value == "matched-model"
    assert ws.cell(matched, 12).value == "vendor/matched-model"
    assert ws.cell(matched, 14).value == "Matched Model"
    assert ws.cell(matched, 15).value == 131072
    assert ws.cell(matched, 16).value == "base/version/annex; effort unspecified on one side"
    assert ws.cell(matched, 17).value == "artificial-analysis"
    assert ws.cell(matched, 18).value == OR_MODELS_URL
    assert ws.cell(matched, 19).value == AA_META["retrieved_at_utc"]
    assert ws.cell(matched, 20).value == OR_META["retrieved_at_utc"]
    assert ws.cell(matched, 22).value == "AA benchmark + OpenRouter price"

    or_only = _row_number(ws, "Oronly Model")
    assert ws.cell(or_only, 3).value is None
    assert ws.cell(or_only, 4).value is None
    assert ws.cell(or_only, 5).value == pytest.approx(3.0)
    assert ws.cell(or_only, 6).value == pytest.approx(4.0)
    assert ws.cell(or_only, 11).value is None
    assert ws.cell(or_only, 12).value == "vendor/oronly-model"
    assert ws.cell(or_only, 16).value == "OpenRouter only; no AA identity match"
    assert ws.cell(or_only, 17).value == "unverified"
    assert ws.cell(or_only, 19).value is None
    assert ws.cell(or_only, 20).value == OR_META["retrieved_at_utc"]
    assert ws.cell(or_only, 22).value == "OpenRouter price only"
    assert ws.cell(or_only, 10).value is None

    assert stats == {
        "aa_selected": 2,
        "or_costed_short": 2,
        "aa_or_matched": 1,
        "aa_variants_matched": 1,
        "matched_rows": 1,
        "rows": 3,
        "pareto_rows": 1,
        "pareto_free_rows": 0,
    }


def test_comparison_marks_paid_frontier_and_best_free() -> None:
    wb = _comparison_workbook()
    aa_rows = [
        _aa_row("alpha-paid", "Alpha Paid", 50.0),
        _aa_row("beta-paid", "Beta Paid", 60.0),
        _aa_row("gamma-dominated", "Gamma Dominated", 55.0),
        _aa_row("delta-free", "Delta Free", 41.0),
        _aa_row("epsilon-free", "Epsilon Free", 12.0),
    ]
    or_models = [
        _or_model("alpha-paid", "Alpha Paid", "0.000001", "0.000002", "0.0000005"),
        _or_model("beta-paid", "Beta Paid", "0.000002", "0.000003", "0.000001"),
        _or_model("gamma-dominated", "Gamma Dominated", "0.000003", "0.000004", "0.0000015"),
        _or_model("delta-free", "Delta Free", "0", "0"),
        _or_model("epsilon-free", "Epsilon Free", "0", "0"),
    ]

    stats = rebuild_comparison_v2(wb, aa_rows, AA_META, or_models, OR_META)
    ws = wb["Vergleich Marktplätze"]

    alpha = _row_number(ws, "Alpha Paid")
    beta = _row_number(ws, "Beta Paid")
    gamma = _row_number(ws, "Gamma Dominated")
    delta = _row_number(ws, "Delta Free")
    epsilon = _row_number(ws, "Epsilon Free")

    assert ws.cell(alpha, 10).value == "JA"
    assert ws.cell(beta, 10).value == "JA"
    assert ws.cell(gamma, 10).value is None
    assert ws.cell(delta, 10).value == "JA (Free)"
    assert ws.cell(epsilon, 10).value is None

    pareto_values = [ws.cell(row, 10).value for row in (alpha, beta, gamma, delta, epsilon)]
    assert pareto_values.count("JA") == 2
    assert pareto_values.count("JA (Free)") == 1

    assert "E2F0D9" in _fill_rgb(ws, alpha, 1)
    assert "E2F0D9" in _fill_rgb(ws, alpha, 10)
    assert "E2F0D9" in _fill_rgb(ws, beta, 1)
    assert "E2F0D9" in _fill_rgb(ws, beta, 10)
    assert "DDEBF7" in _fill_rgb(ws, delta, 1)
    assert "DDEBF7" in _fill_rgb(ws, delta, 10)
    assert "E2F0D9" not in _fill_rgb(ws, gamma, 10)
    assert "DDEBF7" not in _fill_rgb(ws, gamma, 10)
    assert "E2F0D9" not in _fill_rgb(ws, epsilon, 10)
    assert "DDEBF7" not in _fill_rgb(ws, epsilon, 10)

    assert stats["pareto_rows"] == 2
    assert stats["pareto_free_rows"] == 1
    assert stats["matched_rows"] == 5
    assert stats["rows"] == 5


def test_comparison_missing_paid_cache_is_unverified_and_free_gets_zero() -> None:
    wb = _comparison_workbook()
    profile_ws = wb["Kostenprofil OpenRouter"]
    aa_rows = [
        _aa_row("missing-cache-paid", "Missing Cache Paid", 48.0),
        _aa_row("explicit-free", "Explicit Free", 33.0),
    ]
    paid_or = _or_model("missing-cache-paid", "Missing Cache Paid", "0.000001", "0.000002")
    free_or = _or_model("explicit-free", "Explicit Free", "0", "0")

    stats = rebuild_comparison_v2(wb, aa_rows, AA_META, [paid_or, free_or], OR_META)
    ws = wb["Vergleich Marktplätze"]

    paid_prices = price_values(paid_or)
    assert paid_prices == (1.0, 2.0, None, None)
    assert weighted_task_cost(paid_prices[0], paid_prices[1], paid_prices[2], profile_ws) is None

    paid = _row_number(ws, "Missing Cache Paid")
    assert ws.cell(paid, 5).value == pytest.approx(1.0)
    assert ws.cell(paid, 6).value == pytest.approx(2.0)
    assert ws.cell(paid, 7).value is None
    assert ws.cell(paid, 8).value is None
    paid_formula = str(ws.cell(paid, 9).value)
    assert paid_formula.startswith(f"=IF(COUNTA(E{paid}:H{paid})>0,")
    assert f"NOT(ISNUMBER(G{paid}))" in paid_formula
    assert "unverified" in str(ws.cell(paid, 22).value)
    assert "Cache-Read-Preis fehlt" in str(ws.cell(paid, 22).value)
    assert "unverified" in str(ws.cell(paid, 23).value)
    assert ws.cell(paid, 10).value is None

    free_prices = price_values(free_or)
    assert free_prices == (0.0, 0.0, 0.0, 0.0)
    assert weighted_task_cost(free_prices[0], free_prices[1], free_prices[2], profile_ws) == 0.0

    free = _row_number(ws, "Explicit Free")
    assert ws.cell(free, 5).value == 0.0
    assert ws.cell(free, 6).value == 0.0
    assert ws.cell(free, 7).value == 0.0
    assert ws.cell(free, 8).value == 0.0
    assert str(ws.cell(free, 9).value).startswith(f"=IF(COUNTA(E{free}:H{free})>0,")
    assert "unverified" not in str(ws.cell(free, 22).value)
    assert ws.cell(free, 10).value == "JA (Free)"

    assert stats["pareto_rows"] == 0
    assert stats["pareto_free_rows"] == 1


def test_weighted_task_cost_known_example() -> None:
    profile_ws = _comparison_workbook()["Kostenprofil OpenRouter"]
    # Profile: C8=0.5, C9=0.5, E8=100, G8=20, E9=100, F9=10, G9=20.
    # Prices ($/1M): input 1.0, output 2.0, cached read 0.5.
    # 0.5 * (100*1.0 + 20*2.0)/1_000_000 + 0.5 * (100*1.0 + 10*0.5 + 20*2.0)/1_000_000
    # = 0.5*140/1_000_000 + 0.5*145/1_000_000 = 0.0001425
    assert weighted_task_cost(1.0, 2.0, 0.5, profile_ws) == pytest.approx(0.0001425)

    formula = weighted_formula(6, "E")
    assert formula.startswith("=IF(COUNTA(E6:H6)>0,")
    assert "NOT(ISNUMBER(G6))" in formula
    for reference in (
        "'Kostenprofil OpenRouter'!$C$8",
        "'Kostenprofil OpenRouter'!$C$9",
        "'Kostenprofil OpenRouter'!$E$8",
        "'Kostenprofil OpenRouter'!$G$8",
        "'Kostenprofil OpenRouter'!$E$9",
        "'Kostenprofil OpenRouter'!$F$9",
        "'Kostenprofil OpenRouter'!$G$9",
    ):
        assert reference in formula
    assert "E6" in formula
    assert "F6" in formula
    assert "G6" in formula

    # Asymmetric weights guard against swapping the two task profiles:
    # 0.25 * (200*2.0 + 10*3.0)/1_000_000 + 0.75 * (50*2.0 + 100*0.4 + 30*3.0)/1_000_000
    # = 0.25*430/1_000_000 + 0.75*230/1_000_000 = 0.00028
    profile_ws["C8"] = 0.25
    profile_ws["C9"] = 0.75
    profile_ws["E8"] = 200.0
    profile_ws["G8"] = 10.0
    profile_ws["E9"] = 50.0
    profile_ws["F9"] = 100.0
    profile_ws["G9"] = 30.0
    assert weighted_task_cost(2.0, 3.0, 0.4, profile_ws) == pytest.approx(0.00028)


def test_weighted_task_cost_missing_profile_or_cache() -> None:
    profile_ws = _comparison_workbook()["Kostenprofil OpenRouter"]
    assert weighted_task_cost(1.0, 2.0, 0.5, profile_ws) is not None

    for cell_ref in ("C8", "C9", "E8", "G8", "E9", "F9", "G9"):
        saved = profile_ws[cell_ref].value
        profile_ws[cell_ref].value = None
        assert weighted_task_cost(1.0, 2.0, 0.5, profile_ws) is None, cell_ref
        profile_ws[cell_ref].value = saved

    # Cache price is required while the with-cache profile uses cached tokens.
    assert weighted_task_cost(1.0, 2.0, None, profile_ws) is None

    # With C9=0 the cache price is not required:
    # 0.5 * (100*1.0 + 20*2.0)/1_000_000 + 0 = 0.00007
    profile_ws["C9"] = 0.0
    assert weighted_task_cost(1.0, 2.0, None, profile_ws) == pytest.approx(0.00007)
    profile_ws["C9"] = 0.5

    # Booleans are not numeric prices (is_numeric_cell_value rejects bool).
    assert weighted_task_cost(True, 2.0, 0.5, profile_ws) is None
    assert weighted_task_cost(1.0, True, 0.5, profile_ws) is None
    assert weighted_task_cost(1.0, 2.0, True, profile_ws) is None

    for cell_ref in ("C8", "E9"):
        saved = profile_ws[cell_ref].value
        profile_ws[cell_ref].value = True
        assert weighted_task_cost(1.0, 2.0, 0.5, profile_ws) is None, cell_ref
        profile_ws[cell_ref].value = saved
