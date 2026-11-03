from __future__ import annotations

import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

import openpyxl


ERROR_TOKENS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!"}
SHEETS = ["OpenCode Zen", "Vergleich Marktplätze", "OpenRouter Free", "whichllm - local Bench", "Benchmarks"]


def review(path: Path) -> dict[str, object]:
    wb = openpyxl.load_workbook(path, data_only=False)
    values = openpyxl.load_workbook(path, data_only=True)
    result: dict[str, object] = {
        "path": str(path),
        "sheets": wb.sheetnames,
        "defined_names": list(wb.defined_names),
        "external_links": len(wb._external_links),
        "zip_testzip": None,
        "sheet_details": {},
    }
    with zipfile.ZipFile(path) as archive:
        result["zip_testzip"] = archive.testzip()

    for name in SHEETS:
        ws = wb[name]
        value_ws = values[name]
        formulas: list[dict[str, object]] = []
        formula_errors: list[str] = []
        magic_formula_hits: list[dict[str, object]] = []
        strings: list[dict[str, object]] = []
        nonempty = Counter()
        for row in ws.iter_rows():
            for cell in row:
                value = cell.value
                if value is not None:
                    nonempty[cell.column_letter] += 1
                if isinstance(value, str):
                    if value.startswith("="):
                        cached = value_ws[cell.coordinate].value
                        formulas.append({"cell": cell.coordinate, "formula": value, "cached": cached})
                        if re.search(r"\b(?:79\.3|109|10)\b", value):
                            magic_formula_hits.append({"cell": cell.coordinate, "formula": value})
                    elif value in ERROR_TOKENS:
                        formula_errors.append(cell.coordinate)
                    elif any(token in value.lower() for token in ("source", "quelle", "stand", "unverified", "openrouter", "artificial")):
                        strings.append({"cell": cell.coordinate, "value": value})
        result["sheet_details"][name] = {
            "max_row": ws.max_row,
            "max_column": ws.max_column,
            "state": ws.sheet_state,
            "freeze_panes": str(ws.freeze_panes),
            "merged_ranges": [str(rng) for rng in ws.merged_cells.ranges],
            "autofilter": str(ws.auto_filter.ref),
            "formula_count": len(formulas),
            "formulas": formulas[:200],
            "formula_error_tokens": formula_errors,
            "magic_formula_hits": magic_formula_hits[:200],
            "source_like_strings": strings[:200],
            "nonempty_columns": dict(nonempty),
        }
    return result


if __name__ == "__main__":
    print(json.dumps(review(Path(sys.argv[1])), ensure_ascii=False, indent=2, default=str))
