from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

import openpyxl
from openpyxl.comments import Comment
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import SeriesLabel
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "workbook" / "Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx"
RUN_DATE = datetime.now().strftime("%Y-%m-%d")
BACKUP = ROOT / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktplätze.backup_{RUN_DATE.replace('-', '')}.xlsx"
UPDATED = ROOT / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_{RUN_DATE.replace('-', '')}_v2.xlsx"
DATA_DIR = ROOT / "data"
AA_URL = "https://artificialanalysis.ai/api/v2/language/models/free"
AA_DOCS = "https://artificialanalysis.ai/data-api/docs#getLanguageModelsFree"
OR_MODELS_URL = "https://openrouter.ai/api/v1/models"
OR_BENCHMARK_URL = "https://openrouter.ai/api/v1/benchmarks"
ZEN_URL = "https://dev.opencode.ai/v2/docs/console/models/"
ZEN_DOCS = "https://dev.opencode.ai/docs/zen"
LOG_REPORT = ROOT / "analysis" / "openrouter_token_profile_since_20260602_20261013.json"
USER_AGENT = "automatisierter-benchmark-abgleich/2026-10-13"


class TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self._table: list[list[str]] | None = None
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self._table = []
        elif self._table is not None and tag == "tr":
            self._row = []
        elif self._row is not None and tag in {"th", "td"}:
            self._cell = []

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"th", "td"} and self._row is not None and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._table is not None and self._row is not None:
            if self._row:
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            self.tables.append(self._table)
            self._table = None


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_path(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


EFFORT_ALIASES = {
    "minimal": "min",
    "minimum": "min",
    "low": "low",
    "medium": "medium",
    "med": "medium",
    "high": "high",
    "xhigh": "xhigh",
    "max": "max",
    "maximum": "max",
    "reasoning": "reasoning",
    "thinking": "reasoning",
    "nonreasoning": "none",
    "non-thinking": "none",
    "nonthinking": "none",
}
GENERIC_IDENTITY_TOKENS = {
    "latest", "preview", "free", "model", "models", "chat", "instruct", "instruction",
}
LONG_CONTEXT_MARKERS = (":extended", ":long", "-long-context", "-longcontext", "-extended-context", "-extendedcontext")


def model_effort(value: object) -> str:
    text = str(value or "").lower().replace("_", "-")
    for raw, canonical in EFFORT_ALIASES.items():
        if re.search(rf"(?<![a-z]){re.escape(raw)}(?![a-z])", text):
            return canonical
    return "unspecified"


def model_identity_key(value: object) -> str:
    text = str(value or "").lower()
    text = re.sub(r"20\d{6}(?!\d)", "", text)
    text = re.sub(r"\([^)]*\)", " ", text)
    tokens = re.findall(r"[a-z]+|\d+", text)
    kept: list[str] = []
    for token in tokens:
        if token in GENERIC_IDENTITY_TOKENS or token in EFFORT_ALIASES:
            continue
        kept.append(token)
    return "".join(kept)


def provider_key(value: object) -> str:
    text = normalize(value)
    aliases = {
        "google": "google", "openai": "openai", "anthropic": "anthropic", "qwen": "qwen",
        "alibaba": "qwen", "deepseek": "deepseek", "moonshot": "moonshot", "kimi": "moonshot",
        "mistral": "mistral", "mistralai": "mistral", "xai": "xai", "zai": "zai",
        "glm": "zai", "minimax": "minimax", "meta": "meta", "microsoft": "microsoft",
        "nvidia": "nvidia", "cohere": "cohere", "perplexity": "perplexity", "xiaomi": "xiaomi",
    }
    for fragment, canonical in aliases.items():
        if fragment in text:
            return canonical
    return text


def aa_identity(row: dict[str, Any]) -> tuple[str, str, str]:
    creator = provider_key((row.get("model_creator") or {}).get("name"))
    slug = str(row.get("slug") or "")
    name = str(row.get("name") or "")
    return model_identity_key(slug or name), model_effort(f"{slug} {name}"), creator


def or_identity(model: dict[str, Any]) -> tuple[str, str, str]:
    model_id = str(model.get("id") or "")
    tail = model_id.split("/", 1)[-1].split(":", 1)[0]
    canonical = str(model.get("canonical_slug") or "").split("/", 1)[-1]
    name = str(model.get("name") or "")
    return model_identity_key(canonical or tail or name), model_effort(f"{tail} {canonical} {name}"), provider_key(model_id.split("/", 1)[0])


def identity_label(key: str, effort: str) -> str:
    return f"{key}@{effort}" if key else "unresolved"


def compatible_effort(aa_effort: str, or_effort: str) -> bool:
    return aa_effort == "unspecified" or or_effort == "unspecified" or aa_effort == or_effort


def is_long_context(model: dict[str, Any]) -> bool:
    text = " ".join(str(model.get(key) or "").lower() for key in ("id", "canonical_slug", "name"))
    return any(marker in text for marker in LONG_CONTEXT_MARKERS)


def short_context_models(models: list[dict[str, Any]]) -> list[dict[str, Any]]:
    candidates = [model for model in models if not is_long_context(model)]
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for model in candidates:
        key, effort, provider = or_identity(model)
        grouped.setdefault((key, effort, provider), []).append(model)
    result: list[dict[str, Any]] = []
    for values in grouped.values():
        values.sort(key=lambda model: (int(model.get("context_length") or 0), str(model.get("id") or "")))
        result.append(values[0])
    return result


def build_aa_or_matches(aa_rows: list[dict[str, Any]], or_models: list[dict[str, Any]]) -> dict[int, list[dict[str, Any]]]:
    indexed: dict[str, list[tuple[dict[str, Any], str, str]]] = {}
    for model in or_models:
        key, effort, provider = or_identity(model)
        indexed.setdefault(key, []).append((model, effort, provider))
    matches: dict[int, list[dict[str, Any]]] = {}
    for aa in aa_rows:
        key, effort, provider = aa_identity(aa)
        options = [(model, or_effort, or_provider) for model, or_effort, or_provider in indexed.get(key, []) if compatible_effort(effort, or_effort)]
        options.sort(key=lambda item: (item[1] != effort, item[2] != provider, str(item[0].get("id") or "")))
        matches[id(aa)] = [item[0] for item in options]
    return matches


def fetch_json(url: str, key: str | None = None, key_header: str = "Authorization") -> dict[str, Any]:
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if key:
        headers[key_header] = f"Bearer {key}" if key_header == "Authorization" else key
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise RuntimeError(f"Unexpected JSON object from {url}")
    return payload


def fetch_aa() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    key = os.environ.get("ARTIFICIAL_ANALYSIS_API_KEY")
    if not key:
        raise RuntimeError("ARTIFICIAL_ANALYSIS_API_KEY is not available")
    pages: list[dict[str, Any]] = []
    page = 1
    while True:
        payload = fetch_json(f"{AA_URL}?page={page}", key, "x-api-key")
        pages.append(payload)
        pagination = payload.get("pagination") or {}
        if pagination.get("has_more") is False:
            break
        page += 1
        if page > 100:
            raise RuntimeError("Artificial Analysis pagination did not terminate")
    rows = [row for payload in pages for row in payload.get("data", [])]
    ids = [row.get("id") for row in rows]
    if not rows or any(not value for value in ids) or len(ids) != len(set(ids)):
        raise RuntimeError("Artificial Analysis IDs are missing or not unique")
    versions = {str(payload.get("intelligence_index_version")) for payload in pages}
    if len(versions) != 1:
        raise RuntimeError("Artificial Analysis index version changed during pagination")
    meta = {
        "source_url": AA_URL,
        "documentation_url": AA_DOCS,
        "retrieved_at_utc": now_utc(),
        "pages": len(pages),
        "records": len(rows),
        "has_more_final": pages[-1].get("pagination", {}).get("has_more"),
        "page_size": pages[0].get("pagination", {}).get("page_size"),
        "intelligence_index_version": pages[0].get("intelligence_index_version"),
        "tier": pages[0].get("tier"),
    }
    return rows, meta


def fetch_openrouter_models() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    key = os.environ.get("OPENROUTER_API_KEY")
    payload = fetch_json(OR_MODELS_URL, key)
    rows = payload.get("data") or []
    ids = [row.get("id") for row in rows]
    if not rows or any(not value for value in ids) or len(ids) != len(set(ids)):
        raise RuntimeError("OpenRouter model IDs are missing or not unique")
    return rows, {"source_url": OR_MODELS_URL, "retrieved_at_utc": now_utc(), "records": len(rows)}


def fetch_openrouter_benchmarks() -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    key = os.environ.get("OPENROUTER_MANAGEMENT_KEY")
    if not key:
        raise RuntimeError("OPENROUTER_MANAGEMENT_KEY is not available")
    by_task: dict[str, dict[str, Any]] = {}
    meta: dict[str, Any] = {"source_url": OR_BENCHMARK_URL, "retrieved_at_utc": now_utc(), "tasks": {}}
    for task in ("intelligence", "coding", "agentic"):
        payload = fetch_json(f"{OR_BENCHMARK_URL}?source=artificial-analysis&task_type={task}", key)
        task_meta = payload.get("meta") or {}
        rows = payload.get("data") or []
        if task_meta.get("source") != "artificial-analysis" or task_meta.get("task_type") != task:
            raise RuntimeError(f"OpenRouter benchmark metadata mismatch for {task}")
        slugs = [row.get("model_permaslug") for row in rows]
        if not rows or any(not value for value in slugs) or len(slugs) != len(set(slugs)):
            raise RuntimeError(f"OpenRouter benchmark IDs are missing or not unique for {task}")
        if task_meta.get("model_count") != len(rows):
            raise RuntimeError(f"OpenRouter benchmark count mismatch for {task}")
        by_task[task] = {
            str(row["model_permaslug"]): {**row, "_as_of": task_meta.get("as_of")}
            for row in rows
        }
        meta["tasks"][task] = task_meta
    return by_task, meta


def fetch_zen_pricing() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    request = urllib.request.Request(ZEN_URL, headers={"Accept": "text/html", "User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=90) as response:
        html = response.read()
    parser = TableParser()
    parser.feed(html.decode("utf-8", errors="replace"))
    price_table = next(
        (table for table in parser.tables if table and table[0][:5] == ["Model", "Input", "Output", "Cached Read", "Cached Write"]),
        None,
    )
    model_table = next((table for table in parser.tables if table and table[0][:2] == ["Model", "Model ID"]), None)
    if not price_table or not model_table:
        raise RuntimeError("OpenCode Zen pricing/model tables were not found")
    model_ids = {normalize(row[0]): row[1] for row in model_table[1:] if len(row) >= 2}

    def price(value: str) -> float | None:
        if value.lower() == "free":
            return 0.0
        if value.strip() == "-":
            return None
        matches = re.findall(r"\$([0-9]+(?:\.[0-9]+)?)", value)
        return float(matches[-1]) if matches else None

    rows: list[dict[str, Any]] = []
    for row in price_table[1:]:
        if len(row) < 5:
            continue
        model_name = row[0]
        base_name = model_name.split("(", 1)[0].strip()
        rows.append(
            {
                "model": model_name,
                "model_id": model_ids.get(normalize(base_name)),
                "input": price(row[1]),
                "output": price(row[2]),
                "cached_read": price(row[3]),
                "cached_write": price(row[4]),
            }
        )
    meta = {"source_url": ZEN_URL, "documentation_url": ZEN_DOCS, "retrieved_at_utc": now_utc(), "records": len(rows)}
    return rows, meta


def save_snapshot(name: str, meta: dict[str, Any], data: Any) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / name
    path.write_text(json.dumps({"meta": meta, "data": data}, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    return path


def score(aa_row: dict[str, Any] | None, key: str) -> float | None:
    if not aa_row:
        return None
    value = (aa_row.get("evaluations") or {}).get(f"artificial_analysis_{key}_index")
    return value if isinstance(value, (int, float)) else None


def aa_lookup(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        for value in (row.get("slug"), row.get("name")):
            if value:
                result.setdefault(normalize(value), row)
    return result


def price_values(model: dict[str, Any]) -> tuple[float | None, float | None, float | None, float | None]:
    pricing = model.get("pricing") or {}

    def convert(key: str) -> float | None:
        value = pricing.get(key)
        if value in (None, "", "-1", -1):
            return None
        return float(value) * 1_000_000

    return convert("prompt"), convert("completion"), convert("input_cache_read"), convert("input_cache_write")


def openrouter_by_id(models: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(model["id"]): model for model in models if model.get("id")}


def exact_or_for_slug(slug: str, models: list[dict[str, Any]]) -> tuple[str | None, dict[str, Any] | None]:
    target = normalize(slug)
    matches: list[tuple[str, dict[str, Any]]] = []
    for model in models:
        model_id = str(model.get("id") or "")
        tail = model_id.split("/", 1)[-1].split(":", 1)[0]
        if normalize(tail) == target:
            matches.append((model_id, model))
    return matches[0] if len(matches) == 1 else (None, None)


def copy_style(source: openpyxl.cell.cell.Cell, target: openpyxl.cell.cell.Cell) -> None:
    if source.has_style:
        target._style = copy.copy(source._style)
    target.alignment = copy.copy(source.alignment)
    target.number_format = source.number_format


def setup_sheet_title(ws: openpyxl.worksheet.worksheet.Worksheet, title: str, subtitle: str, note: str, end_col: int) -> None:
    end_letter = get_column_letter(end_col)
    ws.merge_cells(f"A1:{end_letter}1")
    ws.merge_cells(f"A2:{end_letter}2")
    ws.merge_cells(f"A3:{end_letter}3")
    ws["A1"] = title
    ws["A2"] = subtitle
    ws["A3"] = note
    for cell in (ws["A1"], ws["A2"], ws["A3"]):
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="1F4E78")
    ws["A2"].font = Font(italic=True, color="404040")
    ws["A3"].font = Font(italic=True, color="7F6000")
    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 30
    ws.row_dimensions[3].height = 36
    ws.sheet_view.showGridLines = True


def apply_header(ws: openpyxl.worksheet.worksheet.Worksheet, row: int, headers: list[str]) -> None:
    fill = PatternFill("solid", fgColor="5B9BD5")
    for index, header in enumerate(headers, 1):
        cell = ws.cell(row, index, header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 52


def weighted_formula(row: int, first_col: str) -> str:
    profile = "'Kostenprofil OpenRouter'"
    cache_read_col = chr(ord(first_col) + 2)
    end_col = chr(ord(first_col) + 3)
    return (
        f'=IF(COUNTA({first_col}{row}:{end_col}{row})>0,'
        f'IF(AND({profile}!$C$9>0,{profile}!$F$9>0,NOT(ISNUMBER({cache_read_col}{row}))),"",'
        f'{profile}!$C$8*(({profile}!$E$8*{first_col}{row}+{profile}!$G$8*{chr(ord(first_col) + 1)}{row})/1000000)+'
        f'{profile}!$C$9*(({profile}!$E$9*{first_col}{row}+{profile}!$F$9*{cache_read_col}{row}+{profile}!$G$9*{chr(ord(first_col) + 1)}{row})/1000000)),"")'
    )


def build_cost_profile(wb: openpyxl.Workbook, report: dict[str, Any]) -> None:
    if "Kostenprofil OpenRouter" in wb.sheetnames:
        wb.remove(wb["Kostenprofil OpenRouter"])
    ws = wb.create_sheet("Kostenprofil OpenRouter")
    setup_sheet_title(
        ws,
        "OpenRouter-Kostenprofil aus dem Aktivitätslog",
        "Empirische Taskprofile für die Kosten-je-Aufgabe-Formeln der Vergleichstabellen",
        "Die Profile werden nach Anfragezahl gewichtet. Der Median einzelner Zeilen ist nicht die Preisgrundlage; cost_cache bleibt ein signiertes Adjustment.",
        10,
    )
    ws["A5"] = "Logquelle"
    ws["B5"] = str(report["input"])
    ws["A6"] = "Zeitraum"
    ws["B6"] = f"{report['date_range']['min']} bis {report['date_range']['max']}"
    headers = ["Profil", "Aufgaben", "Aufgabenanteil", "Kostenanteil", "Uncached Input je Aufgabe", "Cache je Aufgabe", "Output je Aufgabe", "Ist-Kosten je Aufgabe", "Ist-Kosten gesamt", "Cache-Adjustment gesamt"]
    apply_header(ws, 7, headers)
    weighted = report["weighted_cost_profile"]
    profiles = weighted["profiles"]
    for row_number, key in ((8, "without_cache"), (9, "with_cache")):
        profile = profiles[key]
        actual = profile["actual_cost"]
        values = [
            "Ohne Cache" if key == "without_cache" else "Mit Cache",
            profile["rows"],
            profile["task_share"],
            actual["cost_share_of_observed_total"],
            profile["average_tokens_per_task"]["input_uncached"],
            profile["average_tokens_per_task"]["cache"],
            profile["average_tokens_per_task"]["output"],
            actual["cost_total_average_usd_per_row"],
            actual["cost_total_sum_usd"],
            actual["cache_cost_adjustment_sum_usd"],
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row_number, col, value)
    ws["A10"] = "Gewichtet"
    ws["B10"] = weighted["profiles"]["without_cache"]["rows"] + weighted["profiles"]["with_cache"]["rows"]
    ws["C10"] = "=C8+C9"
    ws["D10"] = "=D8+D9"
    ws["H10"] = weighted["actual_cost_reconciliation"]["observed_average_cost_usd_per_task"]
    ws["I10"] = weighted["actual_cost_reconciliation"]["observed_total_cost_usd"]
    ws["J10"] = profiles["without_cache"]["actual_cost"]["cache_cost_adjustment_sum_usd"] + profiles["with_cache"]["actual_cost"]["cache_cost_adjustment_sum_usd"]
    ws["A12"] = "Preisformel"
    ws["B12"] = "(Uncached Input × Inputpreis + Cache × Cached-Read-Preis + Output × Outputpreis) / 1.000.000; getrennt nach den beiden Taskprofilen und mit deren Aufgabenanteil gewichtet."
    ws.merge_cells("B12:J12")
    ws["B12"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[12].height = 42
    ws["A13"] = "Abrechnung"
    billing = report["billing_reconciliation"]
    ws["B13"] = f"Log cost_total: ${billing['observed_log_cost_total_usd']:.6f}; Kontenreferenz: ${billing['provided_account_consumption_usd']:.2f}; Status: {billing['status']}"
    ws.merge_cells("B13:J13")
    ws["B13"].alignment = Alignment(wrap_text=True, vertical="top")
    for col in (3, 4):
        for row in (8, 9, 10):
            ws.cell(row, col).number_format = "0.00%"
    for col in (5, 6, 7):
        for row in (8, 9):
            ws.cell(row, col).number_format = "#,##0.0"
    for col in (8, 9, 10):
        for row in (8, 9, 10):
            ws.cell(row, col).number_format = '$0.000000'
    widths = [22, 12, 14, 14, 24, 18, 20, 20, 18, 24]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "A8"
    ws.auto_filter.ref = "A7:J9"


def benchmark_as_of(items: tuple[dict[str, Any] | None, ...]) -> str | None:
    return next((item.get("_as_of") for item in items if item and item.get("_as_of")), None)


def rebuild_comparison(
    wb: openpyxl.Workbook,
    aa_rows: list[dict[str, Any]],
    aa_meta: dict[str, Any],
    or_models: list[dict[str, Any]],
    or_bench: dict[str, dict[str, Any]],
    zen_rows: list[dict[str, Any]],
) -> dict[str, int]:
    old = wb["Vergleich Marktplätze"]
    position = wb.index(old)
    wb.remove(old)
    ws = wb.create_sheet("Vergleich Marktplätze", position)
    headers = [
        "Model / exakte Variante",
        "Zen Input $/1M", "Zen Output $/1M", "Zen Cached Read $/1M", "Zen Cached Write $/1M", "Zen Kosten / Aufgabe",
        "OpenRouter Input $/1M", "OpenRouter Output $/1M", "OpenRouter Cached Read $/1M", "OpenRouter Cached Write $/1M", "OpenRouter Kosten / Aufgabe",
        "AA Intelligence", "AA Coding", "AA Agentic",
        "OR AA Intelligence", "OR AA Coding", "OR AA Agentic",
        "MATH-500", "AIME 2025", "AIME 2026", "GPQA Diamond",
        "AA slug / ID", "OpenRouter model ID", "OpenRouter permaslug",
        "Benchmark source", "Transport source", "AA as_of / retrieved", "OR as_of", "Release", "Context", "Status", "Notes",
    ]
    for col, width in enumerate([34, 13, 13, 15, 15, 17, 16, 17, 20, 20, 19, 14, 14, 14, 16, 14, 14, 13, 13, 13, 15, 30, 34, 38, 18, 17, 25, 25, 16, 14, 32, 60], 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    setup_sheet_title(
        ws,
        f"Stand: {RUN_DATE} – Vergleich OpenCode Zen und OpenRouter",
        "Die aktive Anbieterübersicht enthält ausschließlich OpenCode Zen und OpenRouter; OpenAI direkt bleibt außerhalb dieser Vergleichstabelle.",
        "AA Intelligence/Coding/Agentic sind die priorisierten Composite-Indizes. MATH-500, AIME und GPQA bleiben leer, wenn keine exakte Primärquelle für die konkrete Variante vorliegt.",
        len(headers),
    )
    apply_header(ws, 4, headers)
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:AF{4 + len(aa_rows) + len(or_models)}"

    zen_by_id = {str(row.get("model_id")): row for row in zen_rows if row.get("model_id")}
    aa_selected = [row for row in aa_rows if isinstance(score(row, "intelligence"), (int, float)) and score(row, "intelligence") > 40]
    aa_selected.sort(key=lambda row: score(row, "intelligence") or -1, reverse=True)
    free_models = [row for row in or_models if str(row.get("id") or "").endswith(":free")]
    free_models.sort(key=lambda row: (or_bench.get("intelligence", {}).get(str(row.get("canonical_slug")), {}).get("intelligence_index") or -1), reverse=True)
    model_rows: list[dict[str, Any]] = []
    for aa in aa_selected:
        slug = str(aa.get("slug") or "")
        or_id, or_model = exact_or_for_slug(slug, or_models)
        or_perm = str((or_model or {}).get("canonical_slug") or "")
        bench_int = or_bench.get("intelligence", {}).get(or_perm)
        bench_coding = or_bench.get("coding", {}).get(or_perm)
        bench_agentic = or_bench.get("agentic", {}).get(or_perm)
        model_rows.append(
            {
                "name": aa.get("name") or slug,
                "aa": aa,
                "or_id": or_id,
                "or_model": or_model,
                "or_perm": or_perm,
                "or_bench": (bench_int, bench_coding, bench_agentic),
                "benchmark_source": "artificial-analysis",
                "transport_source": "artificial-analysis",
                "status": "verified: direct AA composite" if slug else "unverified",
                "notes": "Direct AA Free API; exact AA variant. OpenRouter price only if exact current model ID match exists.",
            }
        )
    for model in free_models:
        model_id = str(model.get("id"))
        perm = str(model.get("canonical_slug") or "")
        if not perm:
            perm = model_id.removesuffix(":free")
        bench = (
            or_bench.get("intelligence", {}).get(perm),
            or_bench.get("coding", {}).get(perm),
            or_bench.get("agentic", {}).get(perm),
        )
        model_rows.append(
            {
                "name": model.get("name") or model_id,
                "aa": None,
                "or_id": model_id,
                "or_model": model,
                "or_perm": perm,
                "or_bench": bench,
                "benchmark_source": "artificial-analysis" if any(bench) else "unverified",
                "transport_source": "openrouter" if any(bench) else "unverified",
                "status": "verified transport: AA via OpenRouter" if any(bench) else "unverified: no exact OR AA benchmark row",
                "notes": "Current OpenRouter :free model; OR prices are from the current public catalog.",
            }
        )

    for row_number, item in enumerate(model_rows, 5):
        aa = item["aa"]
        or_model = item["or_model"]
        or_prices = price_values(or_model) if or_model else (None, None, None, None)
        zen = zen_by_id.get(str(aa.get("slug")) if aa else "")
        values: list[Any] = [
            item["name"],
            (zen or {}).get("input"), (zen or {}).get("output"), (zen or {}).get("cached_read"), (zen or {}).get("cached_write"), None,
            *or_prices, None,
            score(aa, "artificial_analysis") if aa else None,
            score(aa, "coding") if aa else None,
            score(aa, "agentic") if aa else None,
            (item["or_bench"][0] or {}).get("intelligence_index") if item["or_bench"][0] else None,
            (item["or_bench"][1] or {}).get("coding_index") if item["or_bench"][1] else None,
            (item["or_bench"][2] or {}).get("agentic_index") if item["or_bench"][2] else None,
            None, None, None, None,
            aa.get("slug") if aa else None,
            item["or_id"], item["or_perm"],
            item["benchmark_source"], item["transport_source"],
            aa_meta.get("retrieved_at_utc") if aa else None,
            benchmark_as_of(item["or_bench"]),
            aa.get("release_date") if aa else or_model.get("created"),
            or_model.get("context_length") if or_model else None,
            item["status"], item["notes"],
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row_number, col, value)
        ws.cell(row_number, 6).value = weighted_formula(row_number, "B")
        ws.cell(row_number, 11).value = weighted_formula(row_number, "G")
        for col in range(1, len(headers) + 1):
            ws.cell(row_number, col).alignment = Alignment(vertical="top", wrap_text=col >= 22)
        for col in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11):
            ws.cell(row_number, col).number_format = '$0.000000'
        for col in range(12, 18):
            ws.cell(row_number, col).number_format = '0.0'
    note_row = 5 + len(model_rows) + 2
    notes = [
        f"Artificial Analysis direct Free API: {len(aa_rows)} records, {len(aa_selected)} exact variants with Intelligence Index > 40; retrieved {now_utc()}.",
        f"OpenRouter catalog: {len(or_models)} models, {len(free_models)} current :free models; prices are USD per 1M tokens from {OR_MODELS_URL}.",
        "OR AA columns are Artificial Analysis evidence transported by OpenRouter; direct AA columns remain primary. OpenRouter model ID and permaslug are kept separately.",
        "No MATH-500/AIME/GPQA value was imputed from a composite index; absent exact primary evidence remains blank/unverified.",
    ]
    for offset, note in enumerate(notes):
        ws.cell(note_row + offset, 1, note)
        ws.merge_cells(start_row=note_row + offset, start_column=1, end_row=note_row + offset, end_column=len(headers))
        ws.cell(note_row + offset, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.auto_filter.ref = f"A4:AF{4 + len(model_rows)}"
    ws["B4"].comment = Comment("Quelle: OpenCode Zen pricing table; USD je 1 Mio. Tokens; aktueller Abruf wird im Datenquellenblatt dokumentiert.", "Codex")
    ws["G4"].comment = Comment(f"Quelle: OpenRouter model catalog {OR_MODELS_URL}; USD je 1 Mio. Tokens; exakte Provider-ID erforderlich.", "Codex")
    ws["L4"].comment = Comment(f"Primärquelle: Artificial Analysis Free API {AA_DOCS}; direkte API-Antwort.", "Codex")
    return {"aa_selected": len(aa_selected), "free_models": len(free_models), "rows": len(model_rows)}


def rebuild_comparison_v2(
    wb: openpyxl.Workbook,
    aa_rows: list[dict[str, Any]],
    aa_meta: dict[str, Any],
    or_models: list[dict[str, Any]],
    or_meta: dict[str, Any],
    zen_rows: list[dict[str, Any]],
) -> dict[str, int]:
    old = wb["Vergleich Marktplätze"]
    position = wb.index(old)
    wb.remove(old)
    ws = wb.create_sheet("Vergleich Marktplätze", position)
    headers = [
        "Model / Variante", "Modellidentität", "AA Creator",
        "AA Intelligence", "AA Coding", "AA Agentic", "MATH-500", "AIME 2025", "AIME 2026", "GPQA Diamond", "AA Kosten / Aufgabe",
        "Zen Input $/1M", "Zen Output $/1M", "Zen Cached Read $/1M", "Zen Cached Write $/1M", "Zen Kosten / Aufgabe",
        "OpenRouter Input $/1M", "OpenRouter Output $/1M", "OpenRouter Cached Read $/1M", "OpenRouter Cached Write $/1M", "OpenRouter Kosten / Aufgabe",
        "AA slug / ID", "OpenRouter model ID", "OpenRouter canonical slug", "OpenRouter display name", "OR Short Context",
        "Identity match", "Benchmark source", "Price source", "AA retrieved", "OR retrieved", "Release", "Status", "Notes",
    ]
    widths = [34, 32, 18, 14, 14, 14, 13, 13, 13, 15, 18, 13, 13, 17, 18, 17, 17, 18, 21, 21, 20, 30, 36, 38, 34, 14, 34, 18, 22, 25, 25, 16, 34, 60]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    setup_sheet_title(
        ws,
        f"Stand: {RUN_DATE} – Vergleich OpenCode Zen und OpenRouter",
        "Artificial Analysis liefert ausschließlich Benchmarks; OpenRouter liefert Modelle und Preise. OpenCode Go und weitere Interferenzanbieter sind nicht enthalten.",
        "Modellidentität = normalisierter Basisname/Version/Annex plus Reasoning-Effort. Nur die kürzeste verfügbare OpenRouter-Kontextvariante wird angezeigt.",
        len(headers),
    )
    apply_header(ws, 4, headers)
    ws.freeze_panes = "A5"

    aa_selected = [row for row in aa_rows if any(isinstance(score(row, key), (int, float)) for key in ("intelligence", "coding", "agentic"))]
    aa_selected.sort(key=lambda row: (score(row, "intelligence") or -1, str(row.get("name") or "")), reverse=True)
    or_short = short_context_models(or_models)
    or_costed = [model for model in or_short if any(value is not None for value in price_values(model)[:2])]
    matches = build_aa_or_matches(aa_selected, or_costed)
    matched_or_ids: set[str] = set()
    model_rows: list[dict[str, Any]] = []
    for aa in aa_selected:
        aa_key, aa_effort, _ = aa_identity(aa)
        options = matches.get(id(aa), [])
        if not options:
            model_rows.append({"aa": aa, "or_model": None, "identity": identity_label(aa_key, aa_effort), "match": "AA only; no OpenRouter identity match"})
        for or_model in options:
            matched_or_ids.add(str(or_model.get("id") or ""))
            or_key, or_effort, _ = or_identity(or_model)
            match = "exact base/version/annex; effort compatible"
            if aa_effort == "unspecified" or or_effort == "unspecified":
                match = "base/version/annex; effort unspecified on one side"
            model_rows.append({"aa": aa, "or_model": or_model, "identity": identity_label(aa_key, aa_effort), "match": match})
    for or_model in or_costed:
        if str(or_model.get("id") or "") not in matched_or_ids:
            or_key, or_effort, _ = or_identity(or_model)
            model_rows.append({"aa": None, "or_model": or_model, "identity": identity_label(or_key, or_effort), "match": "OpenRouter only; no AA identity match"})
    model_rows.sort(key=lambda item: (score(item["aa"], "intelligence") if item["aa"] else -1, str((item["aa"] or item["or_model"] or {}).get("name") or "")), reverse=True)

    zen_by_identity: dict[str, dict[str, Any]] = {}
    for zen in zen_rows:
        key = model_identity_key(str(zen.get("model_id") or zen.get("model") or ""))
        if key:
            zen_by_identity.setdefault(key, zen)

    cost_profile = wb["Kostenprofil OpenRouter"]
    cache_profile_uses_cached_tokens = (
        isinstance(cost_profile["C9"].value, (int, float))
        and cost_profile["C9"].value > 0
        and isinstance(cost_profile["F9"].value, (int, float))
        and cost_profile["F9"].value > 0
    )

    for row_number, item in enumerate(model_rows, 5):
        aa = item["aa"]
        or_model = item["or_model"]
        or_prices = price_values(or_model) if or_model else (None, None, None, None)
        identity_key = aa_identity(aa)[0] if aa else or_identity(or_model)[0]
        zen = zen_by_identity.get(identity_key)
        missing_cache_price_sources: list[str] = []
        if (
            cache_profile_uses_cached_tokens
            and or_model
            and any(isinstance(or_prices[index], (int, float)) for index in (0, 1))
            and or_prices[2] is None
        ):
            missing_cache_price_sources.append("OpenRouter")
        if (
            cache_profile_uses_cached_tokens
            and zen
            and any(isinstance(zen.get(key), (int, float)) for key in ("input", "output"))
            and zen.get("cached_read") is None
        ):
            missing_cache_price_sources.append("OpenCode Zen")
        aa_task = ((aa or {}).get("artificial_analysis_intelligence_index_cost") or {}).get("cost_per_task") or {}
        status = "AA benchmark + OpenRouter price" if aa and or_model else "AA benchmark only" if aa else "OpenRouter price only"
        notes = (
            "Direct AA composite indices; OpenRouter contributes only model identity and prices. Long-context variants omitted."
            if aa
            else "Short-context OpenRouter catalog model; no exact AA identity match."
        )
        if missing_cache_price_sources:
            warning = "Taskkosten unverified: Cache-Read-Preis fehlt für " + ", ".join(missing_cache_price_sources)
            status = f"{status}; {warning}"
            notes = f"{notes} {warning}; because the empirical task profile contains cached input tokens, no zero price is assumed."
        values: list[Any] = [
            (aa or or_model or {}).get("name"), item["identity"], (aa or {}).get("model_creator", {}).get("name") if aa else None,
            score(aa, "intelligence") if aa else None, score(aa, "coding") if aa else None, score(aa, "agentic") if aa else None,
            None, None, None, None, aa_task.get("total_cost"),
            (zen or {}).get("input"), (zen or {}).get("output"), (zen or {}).get("cached_read"), (zen or {}).get("cached_write"), None,
            *or_prices, None,
            aa.get("slug") if aa else None, or_model.get("id") if or_model else None, or_model.get("canonical_slug") if or_model else None,
            or_model.get("name") if or_model else None, or_model.get("context_length") if or_model else None,
            item["match"], "artificial-analysis" if aa else "unverified", OR_MODELS_URL if or_model else "unverified: no OpenRouter price match",
            aa_meta.get("retrieved_at_utc") if aa else None, or_meta.get("retrieved_at_utc") if or_model else None,
            aa.get("release_date") if aa else or_model.get("created"),
            status,
            notes,
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row_number, col, value)
        ws.cell(row_number, 16).value = weighted_formula(row_number, "L")
        ws.cell(row_number, 21).value = weighted_formula(row_number, "Q")
        for col in range(1, len(headers) + 1):
            ws.cell(row_number, col).alignment = Alignment(vertical="top", wrap_text=col in {1, 2, 22, 23, 24, 25, 27, 34})
        for col in range(11, 22):
            ws.cell(row_number, col).number_format = '$0.000000'
        for col in range(4, 11):
            ws.cell(row_number, col).number_format = '0.0'

    note_row = 5 + len(model_rows) + 2
    notes = [
        f"Artificial Analysis direct Free API: {len(aa_rows)} records; {len(aa_selected)} contain at least one composite index; retrieved {now_utc()}.",
        f"OpenRouter catalog: {len(or_models)} models; {len(or_costed)} short-context models with numeric input/output pricing from {OR_MODELS_URL}.",
        "OpenRouter benchmark scores are intentionally omitted. AA is the sole benchmark source; OpenRouter is used only for model identity, short-context selection and prices.",
        "No MATH-500/AIME/GPQA value was imputed from a composite index; absent exact primary evidence remains blank/unverified.",
    ]
    for offset, note in enumerate(notes):
        ws.cell(note_row + offset, 1, note)
        ws.merge_cells(start_row=note_row + offset, start_column=1, end_row=note_row + offset, end_column=len(headers))
        ws.cell(note_row + offset, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.auto_filter.ref = f"A4:AH{4 + len(model_rows)}"
    ws["L4"].comment = Comment("Quelle: OpenCode Zen pricing table; USD je 1 Mio. Tokens; aktueller Abruf wird im Datenquellenblatt dokumentiert.", "Codex")
    ws["Q4"].comment = Comment(f"Quelle: OpenRouter model catalog {OR_MODELS_URL}; USD je 1 Mio. Tokens; kurze Kontextvariante.", "Codex")
    ws["D4"].comment = Comment(f"Primärquelle: Artificial Analysis Free API {AA_DOCS}; direkte API-Antwort.", "Codex")
    return {"aa_selected": len(aa_selected), "or_costed_short": len(or_costed), "aa_or_matched": len(matched_or_ids), "rows": len(model_rows)}


def rebuild_zen_sheet(wb: openpyxl.Workbook, aa_rows: list[dict[str, Any]], zen_rows: list[dict[str, Any]]) -> int:
    old = wb["OpenCode Zen"]
    position = wb.index(old)
    wb.remove(old)
    ws = wb.create_sheet("OpenCode Zen", position)
    headers = ["Model / exact Zen ID", "Input $/1M", "Output $/1M", "Cached Read $/1M", "Cached Write $/1M", "Kosten / Aufgabe", "AA Coding Index", "AA Agentic Coding", "MATH-500", "AA Agentic Index", "Instruction Following", "Kontext", "Modalität", "Bemerkung / Status"]
    widths = [34, 13, 13, 16, 16, 17, 16, 18, 14, 16, 20, 16, 22, 58]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    setup_sheet_title(ws, f"OpenCode Zen – Preisübersicht, Stand {RUN_DATE}", ZEN_URL, "Preise aus der offiziellen OpenCode-Zen-Tabelle. Benchmarkwerte werden nur bei exakter AA-Modell-ID eingetragen; fehlende Einzelbenchmarks bleiben leer.", len(headers))
    apply_header(ws, 6, headers)
    ws.freeze_panes = "B7"
    lookup = {aa_identity(row)[0]: row for row in aa_rows if aa_identity(row)[0]}
    for row_number, item in enumerate(zen_rows, 7):
        model_id = str(item.get("model_id") or "")
        aa = lookup.get(model_identity_key(model_id or item.get("model")))
        values = [
            f"{item['model']} [{model_id}]" if model_id else item["model"],
            item["input"], item["output"], item["cached_read"], item["cached_write"], None,
            score(aa, "coding"), None, None, score(aa, "agentic"), None,
            None, None,
            "verified: official Zen price" if item.get("model_id") else "unverified: model ID not resolved from official model table",
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row_number, col, value)
        ws.cell(row_number, 6).value = weighted_formula(row_number, "B")
        for col in range(1, len(headers) + 1):
            ws.cell(row_number, col).alignment = Alignment(vertical="top", wrap_text=col in {1, 14})
        for col in range(2, 7):
            ws.cell(row_number, col).number_format = '$0.000000'
        for col in range(7, 12):
            ws.cell(row_number, col).number_format = '0.0'
    note_row = 7 + len(zen_rows) + 2
    notes = [
        f"OpenCode Zen pricing retrieved {now_utc()} from {ZEN_URL}; {len(zen_rows)} pricing rows parsed.",
        f"Artificial Analysis direct scores: {AA_DOCS}; exact ID matches are shown only when the Zen model ID matches an AA slug.",
        "MATH-500, AIME, GPQA and other individual tests are not inferred from AA composite indices and remain blank without exact primary evidence.",
    ]
    for offset, note in enumerate(notes):
        ws.cell(note_row + offset, 1, note)
        ws.merge_cells(start_row=note_row + offset, start_column=1, end_row=note_row + offset, end_column=len(headers))
        ws.cell(note_row + offset, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.auto_filter.ref = f"A6:N{6 + len(zen_rows)}"
    ws["B6"].comment = Comment(f"Quelle: {ZEN_DOCS}; aktuelle Preise aus der offiziellen Modelldokumentation.", "Codex")
    return len(zen_rows)


def rebuild_openrouter_free(wb: openpyxl.Workbook, or_models: list[dict[str, Any]], or_bench: dict[str, dict[str, Any]]) -> int:
    old = wb["OpenRouter Free"]
    position = wb.index(old)
    wb.remove(old)
    ws = wb.create_sheet("OpenRouter Free", position)
    headers = ["#", "Model", "Context", "Input $/1M", "Output $/1M", "Cached Read $/1M", "Cached Write $/1M", "OR AA Intelligence", "OR AA Coding", "OR AA Agentic", "OpenRouter model ID", "OpenRouter permaslug", "Benchmark source", "Transport source", "as_of", "Status"]
    widths = [6, 34, 14, 15, 16, 18, 19, 17, 14, 15, 40, 42, 18, 18, 25, 42]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    setup_sheet_title(ws, f"OpenRouter.ai – aktuelle :free Modelle, Stand {RUN_DATE}", OR_MODELS_URL, "Preise aus dem öffentlichen OpenRouter-Modellkatalog. Benchmarkwerte stammen aus der Artificial-Analysis-Quelle über die OpenRouter-Benchmark-API und bleiben transportseitig getrennt.", len(headers))
    apply_header(ws, 4, headers)
    free = [model for model in or_models if str(model.get("id") or "").endswith(":free")]
    free.sort(key=lambda model: (or_bench.get("intelligence", {}).get(str(model.get("canonical_slug") or ""), {}).get("intelligence_index") or -1), reverse=True)
    for row_number, model in enumerate(free, 5):
        model_id = str(model.get("id"))
        perm = str(model.get("canonical_slug") or model_id.removesuffix(":free"))
        bench = (
            or_bench.get("intelligence", {}).get(perm),
            or_bench.get("coding", {}).get(perm),
            or_bench.get("agentic", {}).get(perm),
        )
        prices = price_values(model)
        values = [
            row_number - 4, model.get("name"), model.get("context_length"), *prices,
            (bench[0] or {}).get("intelligence_index") if bench[0] else None,
            (bench[1] or {}).get("coding_index") if bench[1] else None,
            (bench[2] or {}).get("agentic_index") if bench[2] else None,
            model_id, perm, "artificial-analysis", "openrouter",
            benchmark_as_of(bench),
            "verified: exact current OpenRouter ID and AA transport row" if any(bench) else "unverified: no exact OR AA benchmark row",
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row_number, col, value)
        for col in range(1, len(headers) + 1):
            ws.cell(row_number, col).alignment = Alignment(vertical="top", wrap_text=col >= 11)
        for col in range(4, 8):
            ws.cell(row_number, col).number_format = '$0.000000'
        for col in range(8, 11):
            ws.cell(row_number, col).number_format = '0.0'
    note_row = 5 + len(free) + 2
    ws.cell(note_row, 1, f"{len(free)} current :free models from {OR_MODELS_URL}; retrieved {now_utc()}.")
    ws.merge_cells(start_row=note_row, start_column=1, end_row=note_row, end_column=len(headers))
    ws.cell(note_row, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B5"
    ws.auto_filter.ref = f"A4:P{4 + len(free)}"
    ws["D4"].comment = Comment(f"Quelle: {OR_MODELS_URL}; price units converted from USD/token to USD/1M tokens.", "Codex")
    ws["H4"].comment = Comment(f"Quelle: {OR_BENCHMARK_URL}?source=artificial-analysis&task_type=...; transport_source=openrouter.", "Codex")
    return len(free)


def rebuild_openrouter_models_v2(wb: openpyxl.Workbook, or_models: list[dict[str, Any]]) -> int:
    old_name = "OpenRouter Free" if "OpenRouter Free" in wb.sheetnames else "OpenRouter Modelle"
    old = wb[old_name]
    position = wb.index(old)
    wb.remove(old)
    ws = wb.create_sheet("OpenRouter Modelle", position)
    headers = ["#", "Model", "OpenRouter model ID", "Canonical slug", "Short Context", "Input $/1M", "Output $/1M", "Cached Read $/1M", "Cached Write $/1M", "Price status", "Release / created", "Notes"]
    widths = [6, 36, 42, 42, 15, 16, 17, 20, 21, 22, 18, 56]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    setup_sheet_title(
        ws,
        f"OpenRouter.ai – Modelle und Preise, Stand {RUN_DATE}",
        OR_MODELS_URL,
        "OpenRouter-Benchmarks sind bewusst nicht enthalten. Die zentrale Benchmarkquelle ist Artificial Analysis; diese Tabelle erfasst nur OpenRouter-Modelle und Preise.",
        len(headers),
    )
    apply_header(ws, 5, headers)
    models = [model for model in short_context_models(or_models) if any(value is not None for value in price_values(model)[:2])]
    models.sort(key=lambda model: (str(model.get("name") or ""), str(model.get("id") or "")))
    for row_number, model in enumerate(models, 6):
        prices = price_values(model)
        values = [
            row_number - 5, model.get("name"), model.get("id"), model.get("canonical_slug"), model.get("context_length"), *prices,
            "free" if str(model.get("id") or "").endswith(":free") else "paid/discounted",
            model.get("created"), "short-context selection; long/extended variants omitted when a short variant is available",
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row_number, col, value)
            ws.cell(row_number, col).alignment = Alignment(vertical="top", wrap_text=col in {2, 3, 4, 12})
        for col in range(6, 10):
            ws.cell(row_number, col).number_format = '$0.000000'
    note_row = 6 + len(models) + 2
    ws.cell(note_row, 1, f"{len(models)} short-context OpenRouter models with numeric input/output prices from {OR_MODELS_URL}; retrieved {now_utc()}.")
    ws.merge_cells(start_row=note_row, start_column=1, end_row=note_row, end_column=len(headers))
    ws.cell(note_row, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B6"
    ws.auto_filter.ref = f"A5:L{5 + len(models)}"
    ws["F5"].comment = Comment(f"Quelle: {OR_MODELS_URL}; price units converted from USD/token to USD/1M tokens.", "Codex")
    return len(models)


def rebuild_aa_intelligence_cost_chart(wb: openpyxl.Workbook) -> int:
    """Create the auditable AA Intelligence versus OpenRouter task-cost view."""
    wb.calculation.calcMode = "auto"
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    source = wb["Vergleich Marktplätze"]
    sheet_name = "AA Intelligence vs OR Kosten"
    previous_axis_values: dict[str, int | float] = {}
    if sheet_name in wb.sheetnames:
        previous_ws = wb[sheet_name]
        for cell in ("C4", "E4", "G4", "I4"):
            value = previous_ws[cell].value
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                previous_axis_values[cell] = value
        position = wb.index(wb[sheet_name])
        wb.remove(wb[sheet_name])
    else:
        position = len(wb.sheetnames)
    ws = wb.create_sheet(sheet_name, position)
    headers = [
        "#", "Model / Variante", "Modellidentität", "AA Creator", "AA Intelligence",
        "OpenRouter model ID", "OR Kosten / Aufgabe USD", "OR Task-Kosten × 1000",
        "OR Input $/1M", "OR Output $/1M", "Identity match", "AA retrieved", "OR retrieved",
    ]
    widths = [6, 38, 32, 20, 16, 42, 22, 23, 16, 17, 38, 25, 25]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    # These are deliberately ordinary worksheet cells rather than chart
    # properties: the user can change them in Calc/Excel and the boundary
    # helper series below makes the chart follow the entered rectangle.
    ws["A4"] = "Achsensteuerung"
    ws["B4"] = "X min"
    ws["C4"] = previous_axis_values.get("C4", 0)
    ws["D4"] = "X max"
    ws["E4"] = previous_axis_values.get("E4", 500)
    ws["F4"] = "Y min"
    ws["G4"] = previous_axis_values.get("G4", 0)
    ws["H4"] = "Y max"
    ws["I4"] = previous_axis_values.get("I4", 70)
    ws["J4"] = "Hinweis"
    ws["K4"] = "C4/E4 und G4/I4 anpassen; eine dynamische weiße XY-Grenzserie steuert die Diagrammskalierung."
    ws["L4"] = "Modellnamen erscheinen beim Auswählen/Überfahren eines Punktes als Serienname."
    for cell in ("A4", "B4", "D4", "F4", "H4", "J4", "K4", "L4"):
        ws[cell].alignment = Alignment(vertical="center", wrap_text=True)
    for cell in ("C4", "E4", "G4", "I4"):
        ws[cell].fill = PatternFill("solid", fgColor="FFF2CC")
        ws[cell].font = Font(color="9C0006", bold=True)
        ws[cell].number_format = "0.0"
        ws[cell].alignment = Alignment(horizontal="right", vertical="center")
    ws.row_dimensions[4].height = 34
    # Calc/Excel can import charts unreliably when a series points directly to
    # formula cells. Keep numeric, hidden chart helpers alongside the auditable
    # formula-backed visible table and point the native chart at those helpers.
    ws.cell(5, 14, "_chart_x_numeric")
    ws.cell(5, 15, "_chart_y_numeric")
    ws.cell(5, 16, "_axis_bound_x")
    ws.cell(5, 17, "_axis_bound_y")
    ws.cell(5, 18, "Model label / tooltip series name")
    ws.cell(5, 19, "_chart_x_base")
    ws.cell(5, 20, "_chart_y_base")
    ws.cell(5, 21, "_chart_label")
    ws.cell(5, 22, "_pareto_x_base")
    ws.cell(5, 23, "_pareto_y_base")
    ws.cell(5, 24, "_pareto_label_base")
    ws.cell(5, 25, "_pareto_x")
    ws.cell(5, 26, "_pareto_y")
    ws.cell(5, 27, "_pareto_label")
    ws.column_dimensions["N"].hidden = True
    ws.column_dimensions["O"].hidden = True
    ws.column_dimensions["P"].hidden = True
    ws.column_dimensions["Q"].hidden = True
    ws.column_dimensions["S"].hidden = True
    ws.column_dimensions["T"].hidden = True
    ws.column_dimensions["U"].hidden = True
    for column in ("V", "W", "X", "Y", "Z", "AA"):
        ws.column_dimensions[column].hidden = True
    setup_sheet_title(
        ws,
        f"AA Intelligence Index vs. OpenRouter-Task-Kosten, Stand {RUN_DATE}",
        "Vergleich Marktplätze",
        "Nur Zeilen mit numerischem AA Intelligence Index und numerischem OpenRouter-Task-Kostenwert. Die x-Achse und die sichtbare Skala verwenden die berechneten OpenRouter-Kosten je Aufgabe mit Faktor 1000; der Originalwert bleibt separat nachvollziehbar.",
        len(headers),
    )
    apply_header(ws, 5, headers)
    ws.freeze_panes = "A6"

    profile = wb["Kostenprofil OpenRouter"]
    c8, c9 = profile["C8"].value, profile["C9"].value
    e8, g8 = profile["E8"].value, profile["G8"].value
    e9, f9, g9 = profile["E9"].value, profile["F9"].value, profile["G9"].value

    def numeric(value: object) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    def task_cost_for_source_row(source_row: int) -> float | None:
        input_price = source.cell(source_row, 17).value
        output_price = source.cell(source_row, 18).value
        cached_read_price = source.cell(source_row, 19).value
        if not numeric(input_price) or not numeric(output_price):
            return None
        if numeric(c9) and c9 > 0 and numeric(f9) and f9 > 0 and not numeric(cached_read_price):
            return None
        cached_read_price = float(cached_read_price) if numeric(cached_read_price) else 0.0
        return (
            float(c8) * ((float(e8) * float(input_price) + float(g8) * float(output_price)) / 1_000_000)
            + float(c9) * ((float(e9) * float(input_price) + float(f9) * cached_read_price + float(g9) * float(output_price)) / 1_000_000)
        )

    eligible_source_rows: list[int] = []
    for row in range(5, source.max_row + 1):
        if (
            numeric(source.cell(row, 4).value)
            and numeric(source.cell(row, 17).value)
            and numeric(source.cell(row, 18).value)
            and task_cost_for_source_row(row) is not None
        ):
            eligible_source_rows.append(row)

    # Keep the visible chart table in price order. The chart then consumes a
    # contiguous low-cost prefix while the helper formulas filter dynamically
    # when the threshold cell E4 is changed.
    eligible_source_rows.sort(
        key=lambda source_row: (
            task_cost_for_source_row(source_row),
            -(source.cell(source_row, 4).value or 0),
            str(source.cell(source_row, 1).value or ""),
        )
    )
    for out_row, source_row in enumerate(eligible_source_rows, 6):
        static_cost = task_cost_for_source_row(source_row)
        if static_cost is None:
            raise ValueError(f"Task cost unexpectedly unverified for comparison row {source_row}")
        source_refs = {
            2: f"='Vergleich Marktplätze'!A{source_row}",
            3: f"='Vergleich Marktplätze'!B{source_row}",
            4: f"='Vergleich Marktplätze'!C{source_row}",
            5: f"='Vergleich Marktplätze'!D{source_row}",
            6: f"='Vergleich Marktplätze'!W{source_row}",
            7: f"='Vergleich Marktplätze'!U{source_row}",
            8: f"=G{out_row}*1000",
            9: f"='Vergleich Marktplätze'!Q{source_row}",
            10: f"='Vergleich Marktplätze'!R{source_row}",
            11: f"='Vergleich Marktplätze'!AA{source_row}",
            12: f"='Vergleich Marktplätze'!AD{source_row}",
            13: f"='Vergleich Marktplätze'!AE{source_row}",
        }
        ws.cell(out_row, 1, out_row - 5)
        for col, formula in source_refs.items():
            ws.cell(out_row, col, formula)
        # A static label is intentional: it remains available to chart
        # consumers even before a formula recalculation has taken place.
        ws.cell(out_row, 18, source.cell(source_row, 1).value)
        ws.cell(out_row, 19, static_cost * 1000)
        ws.cell(out_row, 20, source.cell(source_row, 4).value)
        ws.cell(out_row, 21, f'=IF(ISNUMBER(N{out_row}),R{out_row},"")')
        ws.cell(
            out_row,
            14,
            f'=IF(AND($S{out_row}>=$C$4,$S{out_row}<=$E$4,$T{out_row}>=$G$4,$T{out_row}<=$I$4),$S{out_row},"")',
        )
        ws.cell(
            out_row,
            15,
            f'=IF(AND($S{out_row}>=$C$4,$S{out_row}<=$E$4,$T{out_row}>=$G$4,$T{out_row}<=$I$4),$T{out_row},"")',
        )
        for col in range(1, len(headers) + 1):
            ws.cell(out_row, col).alignment = Alignment(vertical="top", wrap_text=col in {2, 3, 6, 11, 12, 13})
        for col in (7, 8, 9, 10):
            ws.cell(out_row, col).number_format = '$0.000000'
        ws.cell(out_row, 5).number_format = '0.0'

    pareto_records: list[tuple[float, float, str]] = []
    best_intelligence = float("-inf")
    for source_row in eligible_source_rows:
        static_cost = task_cost_for_source_row(source_row)
        if static_cost is None:
            raise ValueError(f"Pareto cost unexpectedly unverified for comparison row {source_row}")
        cost = static_cost * 1000
        intelligence = float(source.cell(source_row, 4).value)
        label = str(source.cell(source_row, 1).value or "")
        if intelligence > best_intelligence:
            pareto_records.append((cost, intelligence, label))
            best_intelligence = intelligence
    pareto_start = 6
    for pareto_row, (cost, intelligence, label) in enumerate(pareto_records, pareto_start):
        ws.cell(pareto_row, 22, cost)
        ws.cell(pareto_row, 23, intelligence)
        ws.cell(pareto_row, 24, label)
        ws.cell(
            pareto_row,
            25,
            f'=IF(AND($V{pareto_row}>=$C$4,$V{pareto_row}<=$E$4,$W{pareto_row}>=$G$4,$W{pareto_row}<=$I$4),$V{pareto_row},"")',
        )
        ws.cell(
            pareto_row,
            26,
            f'=IF(AND($V{pareto_row}>=$C$4,$V{pareto_row}<=$E$4,$W{pareto_row}>=$G$4,$W{pareto_row}<=$I$4),$W{pareto_row},"")',
        )
        ws.cell(pareto_row, 27, f'=IF(ISNUMBER(Y{pareto_row}),X{pareto_row},"")')

    bound_start = 6 + len(eligible_source_rows)
    ws.cell(bound_start, 16, "=$C$4")
    ws.cell(bound_start, 17, "=$G$4")
    ws.cell(bound_start + 1, 16, "=$E$4")
    ws.cell(bound_start + 1, 17, "=$I$4")
    ws.cell(bound_start, 18, "")
    ws.cell(bound_start + 1, 18, "")

    note_row = 6 + len(eligible_source_rows) + 2
    notes = [
        f"Datenbasis: {len(eligible_source_rows)} Zeilen aus 'Vergleich Marktplätze' mit AA Intelligence und OpenRouter-Task-Kosten; Pareto-Grenze: {len(pareto_records)} Punkte.",
        "x-Wert = OpenRouter Kosten / Aufgabe in USD × 1000. Die Kostenformel und die empirischen Profilparameter bleiben im Blatt 'Kostenprofil OpenRouter' dokumentiert.",
        "OpenRouter liefert hier ausschließlich Modell-/Preisdaten; alle Benchmarkwerte stammen aus Artificial Analysis.",
        "Die Tabelle ist nach verifizierbaren OpenRouter-Kosten je Aufgabe aufsteigend sortiert. E4 filtert Modellpunkte und liefert zugleich den dynamischen oberen X-Grenzpunkt der weißen XY-Grenzserie; Calc/Excel kann die Achsenticks weiterhin auf einen passenden Schritt runden.",
        "Die Grafik verwendet eine zusammenhängende XY-Hauptserie und eine separate Pareto-Linie. Nur die wenigen Pareto-Punkte erhalten feste Modellnamen; die übrigen Modellnamen stehen in Spalte B/R.",
    ]
    for offset, note in enumerate(notes):
        ws.cell(note_row + offset, 1, note)
        ws.merge_cells(start_row=note_row + offset, start_column=1, end_row=note_row + offset, end_column=len(headers))
        ws.cell(note_row + offset, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.auto_filter.ref = f"A5:M{5 + len(eligible_source_rows)}"

    if eligible_source_rows:
        chart = ScatterChart()
        chart.title = "AA Intelligence Index vs. OpenRouter-Task-Kosten"
        chart.style = 13
        chart.x_axis.title = "OpenRouter-Task-Kosten × 1000 (USD)"
        chart.y_axis.title = "Artificial Analysis Intelligence Index"
        chart.x_axis.scaling.min = None
        chart.x_axis.scaling.max = None
        chart.y_axis.scaling.min = None
        chart.y_axis.scaling.max = None
        chart.height = 14
        chart.width = 26
        # Keep one contiguous main series. Calc is much more reliable when it
        # recalculates one range than when it has to update hundreds of
        # one-point series after E4 changes.
        x_values = Reference(ws, min_col=14, min_row=6, max_row=bound_start - 1)
        y_values = Reference(ws, min_col=15, min_row=6, max_row=bound_start - 1)
        series = Series(y_values, x_values)
        series.tx = SeriesLabel(v="AA Intelligence")
        series.marker.symbol = "circle"
        series.marker.size = 5
        series.marker.graphicalProperties.solidFill = "1F77B4"
        series.marker.graphicalProperties.line.solidFill = "1F77B4"
        series.graphicalProperties.line.noFill = True
        chart.series.append(series)
        pareto_end = pareto_start + len(pareto_records) - 1
        pareto_line = Series(
            Reference(ws, min_col=26, min_row=pareto_start, max_row=pareto_end),
            Reference(ws, min_col=25, min_row=pareto_start, max_row=pareto_end),
        )
        pareto_line.tx = SeriesLabel(v="Pareto-Grenze")
        pareto_line.marker.symbol = "circle"
        pareto_line.marker.size = 5
        pareto_line.marker.graphicalProperties.solidFill = "444444"
        pareto_line.marker.graphicalProperties.line.solidFill = "444444"
        pareto_line.graphicalProperties.line.solidFill = "444444"
        pareto_line.graphicalProperties.line.prstDash = "dot"
        chart.series.append(pareto_line)
        # Add labels only for Pareto points. Calc/Excel can render the literal
        # series name as a permanent label without 254 model label series.
        for pareto_row, (_, _, label) in enumerate(pareto_records, pareto_start):
            label_series = Series(
                Reference(ws, min_col=26, min_row=pareto_row, max_row=pareto_row),
                Reference(ws, min_col=25, min_row=pareto_row, max_row=pareto_row),
            )
            label_series.tx = SeriesLabel(v=label)
            label_series.marker.symbol = "circle"
            label_series.marker.size = 5
            label_series.marker.graphicalProperties.solidFill = "444444"
            label_series.marker.graphicalProperties.line.solidFill = "444444"
            label_series.graphicalProperties.line.noFill = True
            label_series.dLbls = DataLabelList()
            label_series.dLbls.showSerName = True
            label_series.dLbls.showVal = False
            label_series.dLbls.showCatName = False
            label_series.dLbls.showLegendKey = False
            label_series.dLbls.dLblPos = "r"
            chart.series.append(label_series)
        # Calc and Excel do not support linking an axis maximum directly to a
        # worksheet cell. A line-free XY series with no markers still includes
        # its numeric endpoints in Calc's automatic scale but draws no diagonal
        # across the plot. Automatic scaling follows the recalculated boundary
        # formulas instead of a stale chart snapshot.
        axis_bounds = Series(
            Reference(ws, min_col=17, min_row=bound_start, max_row=bound_start + 1),
            Reference(ws, min_col=16, min_row=bound_start, max_row=bound_start + 1),
        )
        axis_bounds.tx = SeriesLabel(v="_axis_bounds")
        axis_bounds.marker.symbol = "none"
        axis_bounds.graphicalProperties.line.noFill = True
        chart.series.append(axis_bounds)
        # Keep the legend compact; the Pareto labels are attached to separate
        # one-point series so Calc/Excel can render only these few names.
        # The axis-bound series is not included in the legend.
        chart.legend = None
        # The chart's numeric and label ranges are intentionally hidden helper
        # columns. OOXML defaults to plotting visible cells only, which makes
        # Calc import the series without any data. Explicitly include hidden
        # cells so Calc and Excel keep the native XY data ranges.
        chart.visible_cells_only = False
        ws.add_chart(chart, "O5")
    return len(eligible_source_rows)


def add_scatter_chart_caches(path: Path) -> None:
    """Legacy diagnostic helper; do not use in production refreshes.

    Static OOXML chart caches can make Calc display a newly written chart, but
    Calc may then keep those values when E4/I4 changes.  Production workbooks
    must rely on the formula-backed helper ranges and Calc recalculation so
    the user-entered axis/data bounds remain dynamic.
    """
    wb = openpyxl.load_workbook(path, data_only=False)
    ws = wb["AA Intelligence vs OR Kosten"]
    rows = [
        row for row in range(6, ws.max_row + 1)
        if isinstance(ws.cell(row, 19).value, (int, float)) and isinstance(ws.cell(row, 20).value, (int, float))
    ]
    base_x = [ws.cell(row, 19).value for row in rows]
    base_y = [ws.cell(row, 20).value for row in rows]
    frontier_rows = [
        row for row in range(6, ws.max_row + 1)
        if isinstance(ws.cell(row, 22).value, (int, float)) and isinstance(ws.cell(row, 23).value, (int, float))
    ]
    frontier = [(ws.cell(row, 22).value, ws.cell(row, 23).value) for row in frontier_rows]
    bound_x = [ws["C4"].value, ws["E4"].value]
    bound_y = [ws["G4"].value, ws["I4"].value]
    axis_bound_start = next(
        (row for row in range(6, ws.max_row + 1) if ws.cell(row, 16).value == "=$C$4"),
        None,
    )
    if axis_bound_start is None:
        raise ValueError("Axis boundary formulas are missing")
    numeric_values = (*base_x, *base_y, *bound_x, *bound_y, *[value for pair in frontier for value in pair])
    if not all(isinstance(value, (int, float)) for value in numeric_values):
        raise ValueError("Scatter chart helper range is not fully numeric")
    valid_main = [(x, y) for x, y in zip(base_x, base_y) if bound_x[0] <= x <= bound_x[1] and bound_y[0] <= y <= bound_y[1]]
    valid_frontier = [(x, y) for x, y in frontier if bound_x[0] <= x <= bound_x[1] and bound_y[0] <= y <= bound_y[1]]

    with ZipFile(path, "r") as source_zip:
        chart_name = next(name for name in source_zip.namelist() if name.startswith("xl/charts/chart") and name.endswith(".xml"))
        chart_xml = source_zip.read(chart_name).decode("utf-8")
        xml_prefix = "c:" if "<c:xVal>" in chart_xml else ""
        tag_prefix = r"(?:[A-Za-z0-9_]+:)?"

        chart_xml = re.sub(
            rf"(<{tag_prefix}numRef><{tag_prefix}f>.*?</{tag_prefix}f>)<{tag_prefix}numCache>.*?</{tag_prefix}numCache>(</{tag_prefix}numRef>)",
            r"\1\2",
            chart_xml,
        )

        def cache(values: list[object]) -> str:
            points = "".join(
                f'<{xml_prefix}pt idx="{index}"><{xml_prefix}v>{format(float(value), ".17g")}</{xml_prefix}v></{xml_prefix}pt>'
                for index, value in enumerate(values)
            )
            return f'<{xml_prefix}numCache><{xml_prefix}formatCode>General</{xml_prefix}formatCode><{xml_prefix}ptCount val="{len(values)}"/>{points}</{xml_prefix}numCache>'

        def values_for_ref(formula: str) -> list[object]:
            if "$N$6:$N$" in formula:
                return [x for x, _ in valid_main]
            if "$O$6:$O$" in formula:
                return [y for _, y in valid_main]
            if "$Y$6:$Y$" in formula:
                return [x for x, _ in valid_frontier]
            if "$Z$6:$Z$" in formula:
                return [y for _, y in valid_frontier]
            if re.search(rf"\$P\${axis_bound_start}:\$P\${axis_bound_start + 1}$", formula):
                return bound_x
            if re.search(rf"\$Q\${axis_bound_start}:\$Q\${axis_bound_start + 1}$", formula):
                return bound_y
            match = re.search(r"\$([YZ])\$(\d+)$", formula)
            if match:
                frontier_index = int(match.group(2)) - 6
                if 0 <= frontier_index < len(frontier):
                    x, y = frontier[frontier_index]
                    if bound_x[0] <= x <= bound_x[1] and bound_y[0] <= y <= bound_y[1]:
                        return [x if match.group(1) == "Y" else y]
                return []
            raise ValueError(f"Unsupported chart reference: {formula}")

        def add_cache(match: re.Match[str]) -> str:
            values = values_for_ref(match.group(2))
            return match.group(1) + match.group(2) + match.group(3) + cache(values) + match.group(4)

        chart_xml, x_matches = re.subn(
            rf"(<{tag_prefix}xVal><{tag_prefix}numRef><{tag_prefix}f>)(.*?)(</{tag_prefix}f>)(</{tag_prefix}numRef>)",
            add_cache,
            chart_xml,
        )
        chart_xml, y_matches = re.subn(
            rf"(<{tag_prefix}yVal><{tag_prefix}numRef><{tag_prefix}f>)(.*?)(</{tag_prefix}f>)(</{tag_prefix}numRef>)",
            add_cache,
            chart_xml,
        )
        expected = 3 + len(frontier_rows)
        if (x_matches, y_matches) != (expected, expected):
            raise ValueError(f"Unexpected XY chart cache counts: x={x_matches}, y={y_matches}, expected={expected}")
        temporary = path.with_suffix(path.suffix + ".chartcache.tmp")
        with ZipFile(temporary, "w", ZIP_DEFLATED) as target_zip:
            for item in source_zip.infolist():
                data = chart_xml.encode("utf-8") if item.filename == chart_name else source_zip.read(item.filename)
                target_zip.writestr(item, data)
    temporary.replace(path)


def add_chart_formula_result_caches(path: Path) -> None:
    """Store initial results for the formula-backed chart helper cells.

    openpyxl writes the formulas but leaves their cached ``<v>`` values empty.
    Calc can then import the native chart as an empty frame.  Caching the
    current results in the worksheet keeps the chart formula-driven: a later
    Calc recalculation replaces these values when E4/I4 changes.  This is
    deliberately different from caching values inside the chart XML, which
    Calc treated as a static snapshot.
    """
    wb = openpyxl.load_workbook(path, data_only=False)
    sheet_name = "AA Intelligence vs OR Kosten"
    ws = wb[sheet_name]
    bounds = tuple(float(ws[cell].value) for cell in ("C4", "E4", "G4", "I4"))
    min_x, max_x, min_y, max_y = bounds

    def numeric(value: object) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    def in_bounds(x: object, y: object) -> bool:
        return numeric(x) and numeric(y) and min_x <= float(x) <= max_x and min_y <= float(y) <= max_y

    values: dict[str, str] = {}
    for row in range(6, ws.max_row + 1):
        base_x = ws.cell(row, 19).value
        base_y = ws.cell(row, 20).value
        pareto_x = ws.cell(row, 22).value
        pareto_y = ws.cell(row, 23).value
        if str(ws.cell(row, 14).value or "").startswith("="):
            values[f"N{row}"] = format(float(base_x), ".17g") if in_bounds(base_x, base_y) else ""
        if str(ws.cell(row, 15).value or "").startswith("="):
            values[f"O{row}"] = format(float(base_y), ".17g") if in_bounds(base_x, base_y) else ""
        if str(ws.cell(row, 25).value or "").startswith("="):
            values[f"Y{row}"] = format(float(pareto_x), ".17g") if in_bounds(pareto_x, pareto_y) else ""
        if str(ws.cell(row, 26).value or "").startswith("="):
            values[f"Z{row}"] = format(float(pareto_y), ".17g") if in_bounds(pareto_x, pareto_y) else ""
    boundary_values = {
        (16, "=$C$4"): min_x,
        (16, "=$E$4"): max_x,
        (17, "=$G$4"): min_y,
        (17, "=$I$4"): max_y,
    }
    found_boundaries: set[tuple[int, str]] = set()
    for row in range(6, ws.max_row + 1):
        for (column, formula), value in boundary_values.items():
            if ws.cell(row, column).value == formula:
                cell_ref = f"{get_column_letter(column)}{row}"
                values[cell_ref] = format(float(value), ".17g")
                found_boundaries.add((column, formula))
    if found_boundaries != set(boundary_values):
        missing = sorted(set(boundary_values) - found_boundaries)
        raise ValueError(f"Chart axis-bound formulas not found: {missing}")

    sheet_path = f"xl/worksheets/sheet{wb.sheetnames.index(sheet_name) + 1}.xml"
    temporary = path.with_suffix(path.suffix + ".formula-cache.tmp")
    with ZipFile(path, "r") as source_zip, ZipFile(temporary, "w", ZIP_DEFLATED) as target_zip:
        for item in source_zip.infolist():
            data = source_zip.read(item.filename)
            if item.filename == sheet_path:
                text = data.decode("utf-8")
                for cell_ref, value in values.items():
                    pattern = re.compile(
                        rf'(<c r="{re.escape(cell_ref)}"[^>]*>.*?<f>.*?</f><v>)(.*?)(</v></c>)',
                        re.DOTALL,
                    )
                    text, count = pattern.subn(rf"\g<1>{value}\g<3>", text, count=1)
                    if count != 1:
                        raise ValueError(f"Formula result cell not found: {cell_ref}")
                data = text.encode("utf-8")
            target_zip.writestr(item, data)
    temporary.replace(path)


def rebuild_sources_sheet(wb: openpyxl.Workbook, records: list[dict[str, Any]], local_status: str) -> None:
    if "Datenquellen" in wb.sheetnames:
        wb.remove(wb["Datenquellen"])
    ws = wb.create_sheet("Datenquellen")
    headers = ["Source ID", "Source / artifact", "URL / path", "Retrieved / as_of", "Records", "SHA-256", "Status", "Notes"]
    widths = [18, 34, 78, 28, 12, 66, 24, 70]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    setup_sheet_title(ws, f"Datenquellen und Provenienz, Stand {RUN_DATE}", "Nicht geheime Quellen- und Laufmetadaten für die Excel-Aktualisierung", "API-Schlüssel werden nicht gespeichert. benchmark_source und transport_source bleiben in den Modelltabellen getrennt.", len(headers))
    apply_header(ws, 5, headers)
    for row_number, record in enumerate(records, 6):
        for col, key in enumerate(("source_id", "source", "url_or_path", "retrieved_or_as_of", "records", "sha256", "status", "notes"), 1):
            ws.cell(row_number, col, record.get(key))
            ws.cell(row_number, col).alignment = Alignment(vertical="top", wrap_text=col in {2, 3, 6, 8})
    local_row = 6 + len(records)
    values = ["lmstudio", "LM Studio inventory", "D:\\LLM-Modelle\\models\\model-list.json; D:\\LLM-Modelle\\models\\gguf-liste.txt", RUN_DATE, None, None, "not updated", local_status]
    for col, value in enumerate(values, 1):
        ws.cell(local_row, col, value)
    ws.freeze_panes = "A6"
    ws.auto_filter.ref = f"A5:H{local_row}"


def rebuild_lmstudio_status(wb: openpyxl.Workbook, status: str) -> None:
    if "LM Studio Status" in wb.sheetnames:
        wb.remove(wb["LM Studio Status"])
    ws = wb.create_sheet("LM Studio Status")
    setup_sheet_title(ws, f"LM Studio-Bestand – Aktualisierungsstatus {RUN_DATE}", "Lokale Modelle werden nur aus einem aktuellen, nachvollziehbaren Inventory übernommen.", status, 5)
    apply_header(ws, 5, ["Prüfpunkt", "Status", "Pfad / Endpoint", "Ergebnis", "Konsequenz"])
    rows = [
        ["model-list.json", "not updated", r"D:\LLM-Modelle\models\model-list.json", "Datei nicht vorhanden", "Vorheriger Workbook-Bestand bleibt unverändert"],
        ["gguf-liste.txt", "not updated", r"D:\LLM-Modelle\models\gguf-liste.txt", "Datei nicht vorhanden", "Keine neue Reconciliation"],
        ["LM Studio API", "not updated", "http://localhost:1234/api/v1/models", "Endpoint nicht erreichbar", "Lokaler Bereich erhält PARTIAL_SUCCESS"],
        ["Blacklist / identity", "reference", r"$HOME\Python-Projekte\Benchmarks\src\benchmark_config.py; model_identity.py", "Regeln vorhanden, aber ohne aktuelles Inventory nicht ausgeführt", "Kein neuer lokaler Datensatz erzeugt"],
    ]
    for row_number, values in enumerate(rows, 6):
        for col, value in enumerate(values, 1):
            ws.cell(row_number, col, value)
            ws.cell(row_number, col).alignment = Alignment(vertical="top", wrap_text=True)
    for col, width in enumerate([24, 18, 68, 36, 48], 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "A6"


def format_workbook_tables(wb: openpyxl.Workbook) -> None:
    """Apply the workbook-wide numeric and table presentation contract."""
    thin = Side(style="thin", color="B7B7B7")
    table_border = Border(left=thin, right=thin, top=thin, bottom=thin)
    decimal_format = "#,##0.0"
    integer_format = "#,##0"
    percentage_format = "0.0%"
    currency_format = "[$$-409][<0.05]#,##0.000;[RED]\\-[$$-409]#,##0.00"
    date_format = "YYYY-MM-DD"
    header_rows = {
        "OpenCode Zen": 6,
        "Vergleich Marktplätze": 4,
        "OpenRouter Modelle": 5,
        "Kostenprofil OpenRouter": 7,
        "Datenquellen": 5,
        "AA Intelligence vs OR Kosten": 5,
        "whichllm - local Bench": 5,
    }

    def header_kind(header: object) -> str:
        text = str(header or "").strip().lower()
        if any(token in text for token in ("_chart_x", "_axis_bound_x", "_pareto_x")):
            return "currency"
        if any(token in text for token in ("_chart_y", "_axis_bound_y", "_pareto_y")):
            return "decimal"
        if any(token in text for token in ("kontext", "context")):
            return "integer"
        if any(token in text for token in ("retrieved", "as_of", "release", "created")):
            return "date"
        if any(token in text for token in ("anteil", "%", "percent", "share")):
            return "percentage"
        if any(token in text for token in ("$", "kosten", "cost", "price")):
            return "currency"
        return "decimal"

    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = True
        start_row = header_rows.get(ws.title, 1)
        if ws.max_row < start_row or ws.max_column < 1:
            continue
        kinds = {
            col: header_kind(ws.cell(start_row, col).value)
            for col in range(1, ws.max_column + 1)
        }
        for row in range(start_row, ws.max_row + 1):
            for col in range(1, ws.max_column + 1):
                cell = ws.cell(row, col)
                cell.border = table_border
                if row == start_row:
                    continue
                kind = kinds[col]
                if kind == "date":
                    if isinstance(cell.value, datetime):
                        cell.number_format = date_format
                elif kind == "integer":
                    cell.number_format = integer_format
                elif kind == "percentage":
                    cell.number_format = percentage_format
                elif kind == "currency":
                    cell.number_format = currency_format
                else:
                    cell.number_format = decimal_format

        # X-axis limits are scaled USD costs; Y-axis limits remain plain
        # decimal benchmark values.
        if ws.title == "AA Intelligence vs OR Kosten":
            for cell_ref in ("C4", "E4"):
                ws[cell_ref].number_format = currency_format
                ws[cell_ref].border = table_border
            for cell_ref in ("G4", "I4"):
                ws[cell_ref].number_format = decimal_format
                ws[cell_ref].border = table_border


def main() -> None:
    if not WORKBOOK.exists():
        raise FileNotFoundError(WORKBOOK)
    if not BACKUP.exists():
        shutil.copy2(WORKBOOK, BACKUP)
    shutil.copy2(WORKBOOK, UPDATED)

    aa_rows, aa_meta = fetch_aa()
    or_models, or_meta = fetch_openrouter_models()
    zen_rows, zen_meta = fetch_zen_pricing()
    report = json.loads(LOG_REPORT.read_text(encoding="utf-8"))

    aa_path = save_snapshot("artificial-analysis-free-snapshot-20261013.json", aa_meta, aa_rows)
    or_path = save_snapshot("openrouter-models-snapshot-20261013.json", or_meta, or_models)
    zen_path = save_snapshot("opencode-zen-pricing-20261013.json", zen_meta, zen_rows)

    wb = openpyxl.load_workbook(UPDATED)
    cost_profile = report["weighted_cost_profile"]
    build_cost_profile(wb, report)
    comparison_stats = rebuild_comparison_v2(wb, aa_rows, aa_meta, or_models, or_meta, zen_rows)
    zen_count = rebuild_zen_sheet(wb, aa_rows, zen_rows)
    or_count = rebuild_openrouter_models_v2(wb, or_models)
    chart_count = rebuild_aa_intelligence_cost_chart(wb)
    local_status = "Inventory paths and LM Studio API are unavailable in this run; local sheet was intentionally not overwritten."
    records = [
        {"source_id": "aa", "source": "Artificial Analysis Free Language Models API", "url_or_path": AA_URL, "retrieved_or_as_of": aa_meta["retrieved_at_utc"], "records": len(aa_rows), "sha256": sha256_path(aa_path), "status": "primary", "notes": f"{aa_meta['pages']} pages; has_more_final={aa_meta['has_more_final']}; index_version={aa_meta['intelligence_index_version']}"},
        {"source_id": "openrouter-models", "source": "OpenRouter model catalog", "url_or_path": OR_MODELS_URL, "retrieved_or_as_of": or_meta["retrieved_at_utc"], "records": len(or_models), "sha256": sha256_path(or_path), "status": "primary for OR prices", "notes": f"{or_count} short-context models with numeric input/output prices"},
        {"source_id": "opencode-zen", "source": "OpenCode Zen pricing/model table", "url_or_path": ZEN_URL, "retrieved_or_as_of": zen_meta["retrieved_at_utc"], "records": len(zen_rows), "sha256": sha256_path(zen_path), "status": "primary for Zen prices", "notes": ZEN_DOCS},
        {"source_id": "openrouter-log", "source": "OpenRouter activity log", "url_or_path": report["input"], "retrieved_or_as_of": report["date_range"]["max"], "records": report["row_count"], "sha256": sha256_path(DATA_DIR / report["input"]), "status": "cost-profile input", "notes": f"cost_total={cost_profile['actual_cost_reconciliation']['observed_total_cost_usd']:.6f} USD; account reconciliation={report['billing_reconciliation']['status']}"},
        {"source_id": "billing-reference", "source": "User-provided OpenRouter account consumption", "url_or_path": str(ROOT / "docs" / "openrouter_billing_reference_20261013.md"), "retrieved_or_as_of": RUN_DATE, "records": None, "sha256": sha256_path(ROOT / "docs" / "openrouter_billing_reference_20261013.md"), "status": "manual reference", "notes": "12.78 USD account consumption for 2026-06-02 through 2026-10-13."},
    ]
    rebuild_sources_sheet(wb, records, local_status)
    rebuild_lmstudio_status(wb, local_status)
    # Keep the previous local inventory visible but make its freshness boundary explicit.
    local_ws = wb["whichllm - local Bench"]
    if "A2:H2" not in {str(rng) for rng in local_ws.merged_cells.ranges}:
        local_ws.merge_cells("A2:H2")
    local_ws["A2"] = "LM Studio inventory: not updated; previous rows retained."
    local_ws["A2"].alignment = Alignment(wrap_text=True, vertical="top")
    local_ws.row_dimensions[2].height = 30
    format_workbook_tables(wb)
    wb.save(UPDATED)
    add_chart_formula_result_caches(UPDATED)
    print(json.dumps({"updated": str(UPDATED), "backup": str(BACKUP), "aa_records": len(aa_rows), "or_models": len(or_models), "or_priced_short": or_count, "zen_rows": zen_count, "comparison": comparison_stats, "chart_rows": chart_count, "local_status": "not updated"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
