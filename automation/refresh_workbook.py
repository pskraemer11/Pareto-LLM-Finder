from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import urllib.parse
import urllib.request
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypeGuard, cast
from zipfile import ZIP_DEFLATED, ZipFile

import openpyxl
from openpyxl.cell import Cell
from openpyxl.chart import Reference, ScatterChart
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import SeriesLabel
from openpyxl.chart.series_factory import SeriesFactory
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries
from openpyxl.worksheet.worksheet import Worksheet

AA_URL = "https://artificialanalysis.ai/api/v2/language/models/free"
AA_DOCS = "https://artificialanalysis.ai/data-api/docs#getLanguageModelsFree"
OR_MODELS_URL = "https://openrouter.ai/api/v1/models?max_price=2"
USER_AGENT = "automatisierter-benchmark-abgleich/2026-10-13"

# Defaults mirror the CLI defaults; run() overwrites these module globals from
# the parsed arguments. They are placeholders for import-time stability only.
_DEFAULT_ROOT = Path(__file__).resolve().parents[1]
ROOT = _DEFAULT_ROOT
WORKBOOK = ROOT / "workbook" / "Preisvergleich OpenCode Go+Zen, Marktpl\u00e4tze.xlsx"
RUN_DATE = datetime.now().strftime("%Y-%m-%d")
_RUN_DATE_COMPACT = RUN_DATE.replace("-", "")
BACKUP = ROOT / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktpl\u00e4tze.backup_{_RUN_DATE_COMPACT}.xlsx"
UPDATED = (
    ROOT / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktpl\u00e4tze_aktualisiert_{_RUN_DATE_COMPACT}_v2.xlsx"
)
OUTPUT = UPDATED
DATA_DIR = ROOT / "data"
LOG_REPORT = ROOT / "analysis" / "openrouter_token_profile_explorer_20260630_20261210.json"


def now_utc() -> str:
    return datetime.now(UTC).isoformat()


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
    "latest",
    "preview",
    "free",
    "model",
    "models",
    "chat",
    "instruct",
    "instruction",
    "it",
}
LONG_CONTEXT_MARKERS = (":extended", ":long", "-long-context", "-longcontext", "-extended-context", "-extendedcontext")


def model_effort(value: object) -> str:
    text = str(value or "").lower().replace("_", "-")
    text = re.sub(r"non[-\s_]+(reasoning|thinking)", r"non\1", text)
    # "Max" in a Qwen model name (qwen3.8-max, Qwen4 Max) is the product
    # tier, not a reasoning effort; a real effort elsewhere still applies.
    text = re.sub(r"((?<![a-z])qwen\d*(?:[.\-]\d+)*[-\s]*)max(?![a-z])", r"\1", text)
    for raw, canonical in EFFORT_ALIASES.items():
        if re.search(rf"(?<![a-z]){re.escape(raw)}(?![a-z])", text):
            return canonical
    return "unspecified"


def model_identity_key(value: object) -> str:
    text = str(value or "").lower()
    text = re.sub(r"non[-\s_]+(reasoning|thinking)", r"non\1", text)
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
        "google": "google",
        "openai": "openai",
        "anthropic": "anthropic",
        "qwen": "qwen",
        "alibaba": "qwen",
        "deepseek": "deepseek",
        "moonshot": "moonshot",
        "kimi": "moonshot",
        "mistral": "mistral",
        "mistralai": "mistral",
        "xai": "xai",
        "zai": "zai",
        "glm": "zai",
        "minimax": "minimax",
        "meta": "meta",
        "microsoft": "microsoft",
        "nvidia": "nvidia",
        "cohere": "cohere",
        "perplexity": "perplexity",
        "xiaomi": "xiaomi",
    }
    for fragment, canonical in aliases.items():
        if fragment in text:
            return canonical
    return text


def aa_identity(row: dict[str, Any]) -> tuple[str, str, str]:
    creator = provider_key((row.get("model_creator") or {}).get("name"))
    slug = str(row.get("slug") or "")
    name = str(row.get("name") or "")
    slug_key = model_identity_key(slug or name)
    name_key = model_identity_key(name)
    key = slug_key
    # AA sometimes puts the release version only in the display name while
    # the slug stays versionless (e.g. slug deepseek-v4-1-flash, name
    # "DeepSeek V4.1 Flash 1214"). Prefer the more specific name key when it
    # extends the slug key by a numeric release suffix, so older OpenRouter
    # versions with the same date-stripped canonical key are not matched.
    if slug_key and name_key != slug_key and name_key.startswith(slug_key) and name_key[len(slug_key) :].isdigit():
        key = name_key
    return key, model_effort(f"{slug} {name}"), creator


def or_identity(model: dict[str, Any]) -> tuple[str, str, str]:
    model_id = str(model.get("id") or "")
    tail = model_id.split("/", 1)[-1].split(":", 1)[0]
    canonical = str(model.get("canonical_slug") or "").split("/", 1)[-1]
    name = str(model.get("name") or "")
    return (
        model_identity_key(canonical or tail or name),
        model_effort(f"{tail} {canonical}"),
        provider_key(model_id.split("/", 1)[0]),
    )


def or_identity_keys(model: dict[str, Any]) -> list[str]:
    # Primary key first (canonical slug, tail/name only as its fallback);
    # the ID-tail key second, so a canonical date rest (e.g. Command A+)
    # cannot hide the model from an AA slug that matches the bare tail.
    primary, _effort, _provider = or_identity(model)
    tail = str(model.get("id") or "").split("/", 1)[-1].split(":", 1)[0]
    keys = [primary]
    tail_key = model_identity_key(tail)
    if tail_key and tail_key not in keys:
        keys.append(tail_key)
    return keys


def identity_label(key: str, effort: str) -> str:
    return f"{key}@{effort}" if key else "unresolved"


def compatible_effort(aa_effort: str, or_effort: str) -> bool:
    return aa_effort == "unspecified" or or_effort == "unspecified" or aa_effort == or_effort


def pareto_frontier(
    candidates: Sequence[tuple[float, float, str, Any]],
) -> list[tuple[float, float, str, Any]]:
    ordered = sorted(candidates, key=lambda item: (item[0], -item[1], item[2]))
    frontier: list[tuple[float, float, str, Any]] = []
    best_intelligence = float("-inf")
    for item in ordered:
        if item[1] > best_intelligence:
            frontier.append(item)
            best_intelligence = item[1]
    return frontier


def is_free_price(prompt: object, completion: object) -> bool:
    """Free model: prompt and completion prices are both exactly 0 USD.

    This mirrors the criterion in price_values(): explicitly free models omit
    cache fields, and all their prices are 0 USD.
    """

    def zero(value: object) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool) and float(value) == 0.0

    return zero(prompt) and zero(completion)


def best_free_candidate(
    candidates: Sequence[tuple[float, float, str, Any]],
) -> tuple[float, float, str, Any] | None:
    """Winner of the free group: highest intelligence; first one on ties.

    Free models share the same task cost (0), so the frontier within the free
    group degenerates to this single model. max() returns the first maximal
    element, which keeps the choice deterministic.
    """
    return max(candidates, key=lambda item: item[1], default=None)


def is_long_context(model: dict[str, Any]) -> bool:
    text = " ".join(str(model.get(key) or "").lower() for key in ("id", "canonical_slug", "name"))
    return any(marker in text for marker in LONG_CONTEXT_MARKERS)


def short_context_models(models: list[dict[str, Any]]) -> list[dict[str, Any]]:
    candidates = [model for model in models if not is_long_context(model)]
    grouped: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = {}
    for model in candidates:
        key, effort, provider = or_identity(model)
        # Variant discriminator from the ID: models sharing a canonical key
        # but with different tails (date/variant suffixes such as -1017,
        # -0731, -0813, -latest in the current snapshot) or different colon
        # variants (e.g. :tee or :free, priced unlike plain) are distinct
        # price rows; identical tail+variant collapses to the shortest context.
        tail_and_variant = str(model.get("id") or "").split("/", 1)[-1]
        tail, _separator, variant = tail_and_variant.partition(":")
        variant_key = variant.lower()
        grouped.setdefault((key, effort, provider, tail.lower(), variant_key), []).append(model)
    result: list[dict[str, Any]] = []
    for values in grouped.values():
        values.sort(key=lambda model: (int(model.get("context_length") or 0), str(model.get("id") or "")))
        result.append(values[0])
    return result


def build_aa_or_matches(
    aa_rows: list[dict[str, Any]], or_models: list[dict[str, Any]]
) -> dict[int, list[dict[str, Any]]]:
    indexed: dict[str, list[tuple[dict[str, Any], str, str]]] = {}
    trailing_zero_indexed: dict[str, list[tuple[dict[str, Any], str, str]]] = {}
    for model in or_models:
        _primary_key, effort, provider = or_identity(model)
        for key in or_identity_keys(model):
            indexed.setdefault(key, []).append((model, effort, provider))
            if len(key) >= 3 and key.endswith("0") and key[-2].isdigit():
                trailing_zero_indexed.setdefault(key[:-1], []).append((model, effort, provider))

    def unique_fallback(
        entries: list[tuple[dict[str, Any], str, str]], aa_effort: str, aa_provider: str
    ) -> list[dict[str, Any]] | None:
        options = [
            (model, or_effort, or_provider)
            for model, or_effort, or_provider in entries
            if compatible_effort(aa_effort, or_effort)
        ]
        options.sort(key=lambda item: (item[1] != aa_effort, item[2] != aa_provider, str(item[0].get("id") or "")))
        by_id: dict[str, dict[str, Any]] = {}
        for model, _or_effort, _or_provider in options:
            by_id.setdefault(str(model.get("id") or ""), model)
        if len(by_id) != 1:
            return None
        return list(by_id.values())

    matches: dict[int, list[dict[str, Any]]] = {}
    for aa in aa_rows:
        key, effort, provider = aa_identity(aa)
        options = [
            (model, or_effort, or_provider)
            for model, or_effort, or_provider in indexed.get(key, [])
            if compatible_effort(effort, or_effort)
        ]
        options.sort(key=lambda item: (item[1] != effort, item[2] != provider, str(item[0].get("id") or "")))
        # A model indexed under both keys must still yield exactly one option.
        seen_or_ids: set[str] = set()
        unique_options: list[tuple[dict[str, Any], str, str]] = []
        for item in options:
            or_id = str(item[0].get("id") or "")
            if or_id in seen_or_ids:
                continue
            seen_or_ids.add(or_id)
            unique_options.append(item)
        if unique_options:
            matches[id(aa)] = [item[0] for item in unique_options]
            continue
        fallback: list[dict[str, Any]] | None = None
        if provider and key.startswith(provider) and len(key) - len(provider) >= 3:
            fallback = unique_fallback(indexed.get(key[len(provider) :], []), effort, provider)
        if fallback is None:
            fallback = unique_fallback(trailing_zero_indexed.get(key, []), effort, provider)
        matches[id(aa)] = fallback if fallback is not None else []
    return matches


def fetch_json(url: str, key: str | None = None, key_header: str = "Authorization") -> dict[str, Any]:
    if urllib.parse.urlparse(url).scheme not in {"http", "https"}:
        raise ValueError(f"Refusing non-http(s) URL: {url!r}")
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if key:
        headers[key_header] = f"Bearer {key}" if key_header == "Authorization" else key
    request = urllib.request.Request(url, headers=headers)  # noqa: S310
    with urllib.request.urlopen(request, timeout=90) as response:  # noqa: S310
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
    return rows, {
        "source_url": OR_MODELS_URL,
        "query_filters": {"max_price": 2},
        "retrieved_at_utc": now_utc(),
        "records": len(rows),
    }


def save_snapshot(name: str, meta: dict[str, Any], data: Any) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / name
    path.write_text(
        json.dumps({"meta": meta, "data": data}, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8"
    )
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

    prompt = convert("prompt")
    completion = convert("completion")
    cache_read = convert("input_cache_read")
    cache_write = convert("input_cache_write")
    # Explicitly free models (prompt and completion both 0 USD) omit cache
    # fields in the API; all their prices are 0 USD, so missing cache prices
    # are 0.0 instead of unverified.
    if prompt == 0.0 and completion == 0.0:
        if cache_read is None:
            cache_read = 0.0
        if cache_write is None:
            cache_write = 0.0
    return prompt, completion, cache_read, cache_write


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


def copy_style(source: Cell, target: Cell) -> None:
    if source.has_style:
        target._style = copy.copy(source._style)
    target.alignment = cast(Alignment, copy.copy(source.alignment))
    target.number_format = source.number_format


def setup_sheet_title(ws: Worksheet, title: str, subtitle: str, note: str, end_col: int) -> None:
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


def apply_header(ws: Worksheet, row: int, headers: list[str]) -> None:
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
        f"=IF(COUNTA({first_col}{row}:{end_col}{row})>0,"
        f'IF(AND({profile}!$C$9>0,{profile}!$F$9>0,NOT(ISNUMBER({cache_read_col}{row}))),"",'
        f"{profile}!$C$8*(({profile}!$E$8*{first_col}{row}+{profile}!$G$8*{chr(ord(first_col) + 1)}{row})/1000000)+"
        f'{profile}!$C$9*(({profile}!$E$9*{first_col}{row}+{profile}!$F$9*{cache_read_col}{row}+{profile}!$G$9*{chr(ord(first_col) + 1)}{row})/1000000)),"")'
    )


def is_numeric_cell_value(value: object) -> TypeGuard[int | float]:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def currency_number_format(value: object) -> str:
    """Use two decimals by default, three below five cents, and enough precision to avoid false zeroes."""
    if is_numeric_cell_value(value) and 0 < abs(float(value)) < 0.0005:
        return "[$$-409]#,##0.000000;[RED]-[$$-409]#,##0.000000;[$$-409]0.000000"
    if is_numeric_cell_value(value) and 0 < abs(float(value)) < 0.05:
        return "[$$-409]#,##0.000;[RED]-[$$-409]#,##0.000;[$$-409]0.000"
    return "[$$-409]#,##0.00;[RED]-[$$-409]#,##0.00;[$$-409]0.00"


def weighted_task_cost(
    input_price: object,
    output_price: object,
    cached_read_price: object,
    profile_ws: Worksheet,
) -> float | None:
    """Calculate the value represented by weighted_formula for number styling."""
    if not is_numeric_cell_value(input_price) or not is_numeric_cell_value(output_price):
        return None
    cache_share = profile_ws["C9"].value
    cache_tokens = profile_ws["F9"].value
    cache_required = (
        is_numeric_cell_value(cache_share)
        and float(cache_share) > 0
        and is_numeric_cell_value(cache_tokens)
        and float(cache_tokens) > 0
    )
    if cache_required and not is_numeric_cell_value(cached_read_price):
        return None
    cache_read = float(cached_read_price) if is_numeric_cell_value(cached_read_price) else 0.0
    c8, c9 = profile_ws["C8"].value, profile_ws["C9"].value
    e8, g8 = profile_ws["E8"].value, profile_ws["G8"].value
    e9, f9, g9 = profile_ws["E9"].value, profile_ws["F9"].value, profile_ws["G9"].value
    required = (c8, c9, e8, g8, e9, f9, g9)
    if not all(is_numeric_cell_value(value) for value in required):
        return None
    return (
        float(c8) * (float(e8) * float(input_price) + float(g8) * float(output_price)) / 1_000_000
        + float(c9)
        * (float(e9) * float(input_price) + float(f9) * cache_read + float(g9) * float(output_price))
        / 1_000_000
    )


def build_cost_profile(wb: openpyxl.Workbook, report: dict[str, Any]) -> None:
    if "Kostenprofil OpenRouter" in wb.sheetnames:
        wb.remove(wb["Kostenprofil OpenRouter"])
    ws = wb.create_sheet("Kostenprofil OpenRouter")
    grain = report.get("grain")
    is_explorer = grain in {"explorer_aggregate", "explorer_requests"}
    is_requests = grain == "explorer_requests"
    setup_sheet_title(
        ws,
        "OpenRouter-Kostenprofil aus dem Aktivitätslog",
        "Empirische Taskprofile für die Kosten-je-Aufgabe-Formeln der Vergleichstabellen",
        "Die Explorer-Profile sind request-gewichtet aus der OpenRouter-Analytics-API (Join über den OpenRouter-Katalog, Coverage im Bericht); Standard-Aufgabengrößen sind die tatsächlichen Ø-Tokens je Request aus den Aggregaten."
        if is_requests
        else "Die Explorer-Profile sind token-gewichtet nach uncached Tokens (keine Request-Anzahl in den Aggregaten verfügbar); die Standard-Aufgabengrößen stammen aus dem Per-Request-Profil vom 13.10.2026. cost_cache wird nicht ausgewiesen, die Explorer-Exporte enthalten keine Cache-Kostenaufspaltung."
        if is_explorer
        else "Die Profile werden nach Anfragezahl gewichtet. Der Median einzelner Zeilen ist nicht die Preisgrundlage; cost_cache bleibt ein signiertes Adjustment.",
        10,
    )
    ws["A5"] = "Logquelle"
    ws["B5"] = str(report["input"])
    ws["A6"] = "Zeitraum"
    ws["B6"] = f"{report['date_range']['min']} bis {report['date_range']['max']}"
    headers = [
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
    if is_explorer and not is_requests:
        headers[1] = "Aggregatzeilen"
        headers[2] = "Anteil uncached Tokens"
        headers[7] = "Ist-Kosten je Aggregatzeile"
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
    cache_adjustment_without = profiles["without_cache"]["actual_cost"]["cache_cost_adjustment_sum_usd"]
    cache_adjustment_with = profiles["with_cache"]["actual_cost"]["cache_cost_adjustment_sum_usd"]
    if is_numeric_cell_value(cache_adjustment_without) and is_numeric_cell_value(cache_adjustment_with):
        ws["J10"] = cache_adjustment_without + cache_adjustment_with
    ws["A12"] = "Preisformel"
    ws["B12"] = (
        "(Uncached Input × Inputpreis + Cache × Cached-Read-Preis + Output × Outputpreis) / 1.000.000; getrennt nach den beiden Taskprofilen und mit deren Aufgabenanteil gewichtet."
    )
    standard_task_tokens = weighted.get("standard_task_uncached_tokens")
    if standard_task_tokens and not is_requests:
        ws["B12"] = (
            f"{ws['B12'].value} Standard-Aufgabengröße uncached: ohne Cache {standard_task_tokens.get('without_cache')}, "
            f"mit Cache {standard_task_tokens.get('with_cache')} Tokens (übernommen aus dem Per-Request-Profil vom 13.10.2026)."
        )
    ws.merge_cells("B12:J12")
    ws["B12"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[12].height = 42
    ws["A13"] = "Abrechnung"
    billing = report["billing_reconciliation"]
    ws["B13"] = (
        f"Log cost_total: ${billing['observed_log_cost_total_usd']:.6f}; Kontenreferenz: ${billing['provided_account_consumption_usd']:.2f}; Status: {billing['status']}"
    )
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
            ws.cell(row, col).number_format = "$0.000000"
    widths = [22, 12, 14, 14, 24, 18, 20, 20, 18, 24]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "A8"
    ws.auto_filter.ref = "A7:J9"


def rebuild_comparison_v2(
    wb: openpyxl.Workbook,
    aa_rows: list[dict[str, Any]],
    aa_meta: dict[str, Any],
    or_models: list[dict[str, Any]],
    or_meta: dict[str, Any],
) -> dict[str, int]:
    old = wb["Vergleich Marktplätze"]
    position = wb.index(old)
    wb.remove(old)
    ws = wb.create_sheet("Vergleich Marktplätze", position)
    headers = [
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
    widths = [34, 32, 18, 14, 17, 18, 21, 21, 20, 12, 30, 36, 38, 34, 14, 34, 18, 22, 25, 25, 16, 34, 60]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    setup_sheet_title(
        ws,
        f"Stand: {RUN_DATE} – OpenRouter-Modelle mit Artificial-Analysis-Intelligence-Index",
        "Eine Tabelle: AA Intelligence Score plus OpenRouter Input-, Cache-, Output- und Task-Kosten. AA-Zeilen ohne exakten OpenRouter-Preis bleiben mit leeren Kosten sichtbar; OpenCode Zen und OpenAI direkt sind nicht enthalten.",
        "Modellidentität = normalisierter Basisname/Version/Annex plus Reasoning-Effort. Nur die kürzeste verfügbare OpenRouter-Kontextvariante wird angezeigt. Pareto-Zeilen der kostenpflichtigen Gruppe (JA in Spalte J) sind grün hervorgehoben; das beste Free-Modell traegt 'JA (Free)' und ist blau hervorgehoben.",
        len(headers),
    )
    apply_header(ws, 4, headers)
    ws.freeze_panes = "A5"

    aa_selected = [row for row in aa_rows if score(row, "intelligence") is not None]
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
            model_rows.append(
                {
                    "aa": aa,
                    "or_model": None,
                    "identity": identity_label(aa_key, aa_effort),
                    "match": "AA only; no OpenRouter identity match",
                }
            )
        for or_model in options:
            matched_or_ids.add(str(or_model.get("id") or ""))
            or_key, or_effort, _ = or_identity(or_model)
            match = "exact base/version/annex; effort compatible"
            if aa_effort == "unspecified" or or_effort == "unspecified":
                match = "base/version/annex; effort unspecified on one side"
            model_rows.append(
                {"aa": aa, "or_model": or_model, "identity": identity_label(aa_key, aa_effort), "match": match}
            )
    for or_model in or_costed:
        if str(or_model.get("id") or "") not in matched_or_ids:
            or_key, or_effort, _ = or_identity(or_model)
            model_rows.append(
                {
                    "aa": None,
                    "or_model": or_model,
                    "identity": identity_label(or_key, or_effort),
                    "match": "OpenRouter only; no AA identity match",
                }
            )
    model_rows.sort(
        key=lambda item: (
            score(item["aa"], "intelligence") if item["aa"] else -1,
            str((item["aa"] or item["or_model"] or {}).get("name") or ""),
        ),
        reverse=True,
    )

    cost_profile = wb["Kostenprofil OpenRouter"]
    profile_ws = cost_profile
    cache_profile_uses_cached_tokens = (
        isinstance(cost_profile["C9"].value, (int, float))
        and cost_profile["C9"].value > 0
        and isinstance(cost_profile["F9"].value, (int, float))
        and cost_profile["F9"].value > 0
    )

    pareto_candidates: list[tuple[float, float, str, int]] = []
    free_candidates: list[tuple[float, float, str, int]] = []
    for row_number, item in enumerate(model_rows, 5):
        aa = item["aa"]
        or_model = item["or_model"]
        or_prices = price_values(or_model) if or_model else (None, None, None, None)
        missing_cache_price_sources: list[str] = []
        if (
            cache_profile_uses_cached_tokens
            and or_model
            and any(isinstance(or_prices[index], (int, float)) for index in (0, 1))
            and or_prices[2] is None
        ):
            missing_cache_price_sources.append("OpenRouter")
        or_task_for_format = weighted_task_cost(or_prices[0], or_prices[1], or_prices[2], profile_ws)
        intelligence_value = score(aa, "intelligence") if aa else None
        if isinstance(intelligence_value, (int, float)) and isinstance(or_task_for_format, (int, float)):
            candidate = (
                float(or_task_for_format),
                float(intelligence_value),
                str((aa or or_model or {}).get("name") or ""),
                row_number,
            )
            # Two pareto groups: paid models form the frontier; free models
            # (prompt and completion both 0 USD) compete only within their own
            # group, where just the highest intelligence wins.
            if is_free_price(or_prices[0], or_prices[1]):
                free_candidates.append(candidate)
            else:
                pareto_candidates.append(candidate)
        status = (
            "AA benchmark + OpenRouter price"
            if aa and or_model
            else "AA benchmark only"
            if aa
            else "OpenRouter price only"
        )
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
            (aa or or_model or {}).get("name"),
            item["identity"],
            (aa or {}).get("model_creator", {}).get("name") if aa else None,
            intelligence_value,
            *or_prices,
            None,
            None,
            aa.get("slug") if aa else None,
            or_model.get("id") if or_model else None,
            or_model.get("canonical_slug") if or_model else None,
            or_model.get("name") if or_model else None,
            or_model.get("context_length") if or_model else None,
            item["match"],
            "artificial-analysis" if aa else "unverified",
            OR_MODELS_URL if or_model else "unverified: no OpenRouter price match",
            aa_meta.get("retrieved_at_utc") if aa else None,
            or_meta.get("retrieved_at_utc") if or_model else None,
            aa.get("release_date") if aa else or_model.get("created"),
            status,
            notes,
        ]
        for col, value in enumerate(values, 1):
            ws.cell(row_number, col, value)
        ws.cell(row_number, 9).value = weighted_formula(row_number, "E")
        ws.cell(row_number, 9).number_format = currency_number_format(or_task_for_format)
        ws.cell(row_number, 4).number_format = "0.0"
        for col in range(5, 9):
            if is_numeric_cell_value(or_prices[col - 5]):
                ws.cell(row_number, col).number_format = currency_number_format(or_prices[col - 5])
        for col in range(1, len(headers) + 1):
            ws.cell(row_number, col).alignment = Alignment(
                vertical="top", wrap_text=col in {1, 2, 11, 12, 13, 14, 16, 23}
            )

    pareto_row_numbers = [item[3] for item in pareto_frontier(pareto_candidates)]
    pareto_fill = PatternFill("solid", fgColor="E2F0D9")
    for pareto_row in pareto_row_numbers:
        ws.cell(pareto_row, 10).value = "JA"
        for col in range(1, 24):
            ws.cell(pareto_row, col).fill = copy.copy(pareto_fill)
        ws.cell(pareto_row, 10).font = Font(bold=True, color="006100")
        ws.cell(pareto_row, 10).alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
    free_winner = best_free_candidate(free_candidates)
    free_row_numbers = [free_winner[3]] if free_winner is not None else []
    free_fill = PatternFill("solid", fgColor="DDEBF7")
    for free_row in free_row_numbers:
        ws.cell(free_row, 10).value = "JA (Free)"
        for col in range(1, 24):
            ws.cell(free_row, col).fill = copy.copy(free_fill)
        ws.cell(free_row, 10).font = Font(bold=True, color="1F4E78")
        ws.cell(free_row, 10).alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)

    note_row = 5 + len(model_rows) + 2
    notes = [
        f"Artificial Analysis direct Free API: {len(aa_rows)} records; {len(aa_selected)} contain an Intelligence Index; retrieved {now_utc()}.",
        f"OpenRouter catalog: {len(or_models)} models; {len(or_costed)} short-context models with numeric input/output pricing from {OR_MODELS_URL}.",
        "OpenRouter benchmark scores are intentionally omitted. AA is the sole benchmark source; OpenRouter is used only for model identity, short-context selection and prices.",
        "Es wird nur der AA Intelligence Index verwendet; Coding- und Agentic-Indizes veröffentlicht AA nicht mehr und werden nicht geführt.",
        "Free models with 0 USD prompt and output prices are assumed to have 0 USD cache prices and 0 task costs, even when the API provides no cache fields.",
        "Zwei Pareto-Gruppen seit 14.12.2026: Die Pareto-Grenze (Spalte J = JA) wird nur aus kostenpflichtigen Modellen gebildet (Prompt- oder Output-Preis > 0 USD). Free-Modelle (Prompt- und Output-Preis beide 0 USD) bilden eine eigene Gruppe; nur das Free-Modell mit dem hoechsten Intelligence-Wert erhaelt 'JA (Free)' und liegt als einzelner Punkt neben der Grenze, nicht auf ihr. Grund: Free-Modelle sind bei OpenRouter volatil und wurden bisher nur deshalb Grenzpunkte, weil ihre Task-Kosten 0 USD betragen.",
        "Katalog begrenzt auf Prompt-Preis <= 2 USD/1M (max_price=2 in der Abruf-URL); die Pareto-Aussage gilt nur fuer dieses Universum.",
    ]
    for offset, note in enumerate(notes):
        ws.cell(note_row + offset, 1, note)
        ws.merge_cells(start_row=note_row + offset, start_column=1, end_row=note_row + offset, end_column=len(headers))
        ws.cell(note_row + offset, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.auto_filter.ref = f"A4:W{4 + len(model_rows)}"
    ws["E4"].comment = Comment(
        f"Quelle: OpenRouter model catalog {OR_MODELS_URL}; USD je 1 Mio. Tokens; kurze Kontextvariante.", "Codex"
    )
    ws["D4"].comment = Comment(f"Primärquelle: Artificial Analysis Free API {AA_DOCS}; direkte API-Antwort.", "Codex")
    return {
        "aa_selected": len(aa_selected),
        "or_costed_short": len(or_costed),
        "aa_or_matched": len(matched_or_ids),
        "aa_variants_matched": sum(1 for aa in aa_selected if matches.get(id(aa))),
        "matched_rows": sum(1 for item in model_rows if item["aa"] and item["or_model"]),
        "rows": len(model_rows),
        "pareto_rows": len(pareto_row_numbers),
        "pareto_free_rows": len(free_row_numbers),
    }


def rebuild_aa_intelligence_cost_chart(wb: openpyxl.Workbook) -> dict[str, int]:
    """Create the AA Intelligence task-cost view."""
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
        "#",
        "Model / Variante",
        "Modellidentität",
        "AA Creator",
        "AA Intelligence",
        "OpenRouter model ID",
        "OR Kosten / Aufgabe USD",
        "OR Task-Kosten × 1000",
        "OR Input $/1M",
        "OR Output $/1M",
        "Identity match",
        "AA retrieved",
        "OR retrieved",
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
    ws["K4"] = (
        "Steuerzellen in Zeile 4 (gelb, E4 = X max): Die Achse folgt E4 nach oben; die Untergrenze ist das größte X der bezahlten Pareto-Punkte, damit die Pareto-Linie vollständig sichtbar bleibt; kleinere E4-Werte filtern nur die übrigen Modellpunkte."
    )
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
        "Ein XY-Diagramm: AA Intelligence gegen verifizierte OpenRouter-Task-Kosten. E4 (Zeile 4) steuert den X-Max nach oben; Untergrenze: größtes bezahltes Pareto-X; die Y-Achse folgt den Daten.",
        len(headers),
    )
    apply_header(ws, 5, headers)
    ws.freeze_panes = "A6"

    profile = wb["Kostenprofil OpenRouter"]
    # Dieselben Pflichtzellen wie weighted_task_cost: ohne sie gibt es keine Task-Kosten.
    profile_complete = all(
        is_numeric_cell_value(profile[cell].value) for cell in ("C8", "C9", "E8", "G8", "E9", "F9", "G9")
    )

    def numeric(value: object) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    def task_cost_for_source_row(source_row: int) -> float | None:
        if not profile_complete:
            return None
        return weighted_task_cost(
            source.cell(source_row, 5).value,
            source.cell(source_row, 6).value,
            source.cell(source_row, 7).value,
            profile,
        )

    eligible_source_rows: list[int] = []
    for row in range(5, source.max_row + 1):
        if (
            numeric(source.cell(row, 4).value)
            and numeric(source.cell(row, 5).value)
            and numeric(source.cell(row, 6).value)
            and task_cost_for_source_row(row) is not None
        ):
            eligible_source_rows.append(row)

    # Keep the visible chart table in price order. The chart then consumes a
    # contiguous low-cost prefix while the helper formulas filter dynamically
    # when the threshold cell E4 is changed.
    eligible_source_rows.sort(
        key=lambda source_row: (
            task_cost_for_source_row(source_row),
            -(cast(float, source.cell(source_row, 4).value or 0)),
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
            6: f"='Vergleich Marktplätze'!L{source_row}",
            7: f"='Vergleich Marktplätze'!I{source_row}",
            8: f"=G{out_row}*1000",
            9: f"='Vergleich Marktplätze'!E{source_row}",
            10: f"='Vergleich Marktplätze'!F{source_row}",
            11: f"='Vergleich Marktplätze'!P{source_row}",
            12: f"='Vergleich Marktplätze'!S{source_row}",
            13: f"='Vergleich Marktplätze'!T{source_row}",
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
        price_source_cols = {9: 5, 10: 6}
        for col in (7, 8, 9, 10):
            ws.cell(out_row, col).number_format = currency_number_format(
                static_cost
                if col == 7
                else static_cost * 1000
                if col == 8
                else source.cell(source_row, price_source_cols[col]).value
            )
        ws.cell(out_row, 5).number_format = "0.0"

    pareto_candidates: list[tuple[float, float, str, str]] = []
    free_candidates: list[tuple[float, float, str, str]] = []
    for source_row in eligible_source_rows:
        static_cost = task_cost_for_source_row(source_row)
        if static_cost is None:
            raise ValueError(f"Pareto cost unexpectedly unverified for comparison row {source_row}")
        cost = static_cost * 1000
        intelligence = float(cast("int | float", source.cell(source_row, 4).value))
        label = str(source.cell(source_row, 1).value or "")
        candidate = (cost, intelligence, label, label)
        # Same two groups as in the comparison sheet: the paid models form the
        # frontier line; the best free model is one labelled point beside it.
        if is_free_price(source.cell(source_row, 5).value, source.cell(source_row, 6).value):
            free_candidates.append(candidate)
        else:
            pareto_candidates.append(candidate)
    pareto_records = [
        (cost, intelligence, label) for cost, intelligence, label, _payload in pareto_frontier(pareto_candidates)
    ]
    free_winner = best_free_candidate(free_candidates)
    free_records = [(free_winner[0], free_winner[1], free_winner[2])] if free_winner is not None else []
    line_records = pareto_records + free_records
    pareto_start = 6
    # Y/Z (cols 25/26) are intentionally not filtered by the axis window
    # (C4/E4/G4/I4): the Pareto line and its labels are always drawn,
    # E4 only filters the main model series (cols 14/15).
    for record_row, (cost, intelligence, label) in enumerate(line_records, pareto_start):
        ws.cell(record_row, 22, cost)
        ws.cell(record_row, 23, intelligence)
        ws.cell(record_row, 24, label)
        ws.cell(
            record_row,
            25,
            f'=IF(ISNUMBER(V{record_row}),V{record_row},"")',
        )
        ws.cell(
            record_row,
            26,
            f'=IF(ISNUMBER(W{record_row}),W{record_row},"")',
        )
        ws.cell(record_row, 27, f'=IF(ISNUMBER(Y{record_row}),X{record_row},"")')

    bound_start = 6 + len(eligible_source_rows)
    ws.cell(bound_start, 16, "=$C$4")
    ws.cell(bound_start, 17, "=$G$4")
    # Axis must include all paid Pareto points; E4 only filters other model
    # points. The best free model sits at x = 0 and never extends the axis.
    if pareto_records:
        pareto_end_for_axis = pareto_start + len(pareto_records) - 1
        ws.cell(bound_start + 1, 16, f"=MAX($E$4,MAX($V$6:$V${pareto_end_for_axis}))")
    else:
        ws.cell(bound_start + 1, 16, "=$E$4")
    ws.cell(bound_start + 1, 17, "=$I$4")
    ws.cell(bound_start, 18, "")
    ws.cell(bound_start + 1, 18, "")

    if pareto_records:
        pareto_x_max_text = f"{max(cost for cost, _intelligence, _label in pareto_records):.2f}".replace(".", ",")
        axis_lower_bound_text = (
            "Die Achse folgt E4 nach oben; ihre Untergrenze ist das größte bezahlte Pareto-X "
            f"(aktuell {pareto_x_max_text}), damit die Pareto-Linie vollständig sichtbar bleibt."
        )
    else:
        axis_lower_bound_text = (
            "Die Achse folgt E4 nach oben; bezahlte Pareto-Punkte fehlen, daher gibt es keine Pareto-Untergrenze."
        )

    note_row = 6 + len(eligible_source_rows) + 2
    notes = [
        f"Datenbasis: {len(eligible_source_rows)} Zeilen aus 'Vergleich Marktplätze' mit AA Intelligence und OpenRouter-Task-Kosten; Pareto-Grenze (nur kostenpflichtige Modelle): {len(pareto_records)} Punkte; bestes Free-Modell als einzelner Punkt: {free_records[0][2] if free_records else 'keins'}.",
        "x-Wert = OpenRouter Kosten / Aufgabe in USD × 1000. Die Kostenformel und die empirischen Profilparameter bleiben im Blatt 'Kostenprofil OpenRouter' dokumentiert.",
        "OpenRouter liefert hier ausschließlich Modell-/Preisdaten; alle Benchmarkwerte stammen aus Artificial Analysis.",
        "Die Tabelle ist nach verifizierbaren OpenRouter-Kosten je Aufgabe aufsteigend sortiert. E4 filtert Modellpunkte und liefert zugleich den dynamischen oberen X-Grenzpunkt der weißen XY-Grenzserie; Calc/Excel kann die Achsenticks weiterhin auf einen passenden Schritt runden.",
        f"Die Grafik verwendet eine zusammenhängende XY-Hauptserie und eine separate Pareto-Linie, die nur kostenpflichtige Modelle verbindet. Nur die Pareto-Punkte und das beste Free-Modell (oranger Einzelpunkt) erhalten feste Modellnamen; die übrigen Modellnamen stehen in Spalte B/R. Die Pareto-Grenze, ihre Beschriftungen und der Free-Punkt werden unabhängig von E4 immer gezeichnet; E4 filtert nur die übrigen Modellpunkte. {axis_lower_bound_text}",
    ]
    if not profile_complete:
        notes.insert(0, "Diagramm uebersprungen: Kostenprofil unvollstaendig (fehlende Profilwerte).")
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
        series = SeriesFactory(y_values, x_values)
        series.tx = SeriesLabel(v="AA Intelligence")
        series.marker.symbol = "circle"
        series.marker.size = 5
        series.marker.graphicalProperties.solidFill = "1F77B4"
        series.marker.graphicalProperties.line.solidFill = "1F77B4"
        series.graphicalProperties.line.noFill = True
        chart.series.append(series)
        pareto_end = pareto_start + len(pareto_records) - 1
        # The frontier line connects only the paid pareto points; the best
        # free model is written after them in the helper columns and gets a
        # separate one-point series, never a segment of the line. With no paid
        # frontier at all, no line is drawn and only the free point remains.
        if pareto_records:
            pareto_line = SeriesFactory(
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
        # Add labels only for pareto and free-winner points. Calc/Excel can
        # render the literal series name as a permanent label without 254
        # model label series.
        for record_index, (_, _, label) in enumerate(line_records):
            record_row = pareto_start + record_index
            marker_color = "ED7D31" if record_index >= len(pareto_records) else "444444"
            label_series = SeriesFactory(
                Reference(ws, min_col=26, min_row=record_row, max_row=record_row),
                Reference(ws, min_col=25, min_row=record_row, max_row=record_row),
            )
            label_series.tx = SeriesLabel(v=label)
            label_series.marker.symbol = "circle"
            # The free winner marker is larger than the main-series markers:
            # Calc draws the main series over the label series, so a same-size
            # orange marker would be hidden except for a thin rim (seen in the
            # 14.12.2026 visual check).
            label_series.marker.size = 9 if marker_color == "ED7D31" else 5
            label_series.marker.graphicalProperties.solidFill = marker_color
            label_series.marker.graphicalProperties.line.solidFill = marker_color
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
        axis_bounds = SeriesFactory(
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

    return {
        "intelligence_rows": len(eligible_source_rows),
        "pareto_points": len(pareto_records),
        "pareto_free_points": len(free_records),
    }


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
        row
        for row in range(6, ws.max_row + 1)
        if isinstance(ws.cell(row, 19).value, (int, float)) and isinstance(ws.cell(row, 20).value, (int, float))
    ]
    base_x = [ws.cell(row, 19).value for row in rows]
    base_y = [ws.cell(row, 20).value for row in rows]
    frontier_rows = [
        row
        for row in range(6, ws.max_row + 1)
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
    # Boundary-series cache follows the upper-bound formula: E4, or the
    # largest Pareto x when that exceeds E4. The main window stays at E4.
    upper_cell = ws.cell(axis_bound_start + 1, 16).value
    if isinstance(upper_cell, str) and re.fullmatch(r"=MAX\(\$E\$4,MAX\(\$V\$6:\$V\$\d+\)\)", upper_cell):
        axis_bound_x = [
            bound_x[0],
            max([float(cast("int | float", bound_x[1])), *[float(cast("int | float", x)) for x, _ in frontier]]),
        ]
    else:
        axis_bound_x = list(bound_x)
    valid_main = [
        (x, y)
        for x, y in zip(base_x, base_y, strict=True)
        if bound_x[0] <= x <= bound_x[1] and bound_y[0] <= y <= bound_y[1]
    ]
    # Pareto frontier is not axis-window filtered (mirrors the Y/Z formulas).
    valid_frontier = list(frontier)

    with ZipFile(path, "r") as source_zip:
        chart_name = next(
            name for name in source_zip.namelist() if name.startswith("xl/charts/chart") and name.endswith(".xml")
        )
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
                f'<{xml_prefix}pt idx="{index}"><{xml_prefix}v>{format(float(cast("int | float", value)), ".17g")}</{xml_prefix}v></{xml_prefix}pt>'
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
                return axis_bound_x
            if re.search(rf"\$Q\${axis_bound_start}:\$Q\${axis_bound_start + 1}$", formula):
                return bound_y
            match = re.search(r"\$([YZ])\$(\d+)$", formula)
            if match:
                frontier_index = int(match.group(2)) - 6
                if 0 <= frontier_index < len(frontier):
                    x, y = frontier[frontier_index]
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

    def numeric(value: object) -> TypeGuard[int | float]:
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
            values[f"N{row}"] = format(float(cast("int | float", base_x)), ".17g") if in_bounds(base_x, base_y) else ""
        if str(ws.cell(row, 15).value or "").startswith("="):
            values[f"O{row}"] = format(float(cast("int | float", base_y)), ".17g") if in_bounds(base_x, base_y) else ""
        # Pareto caches mirror the Y/Z formulas: unfiltered by the axis window.
        if str(ws.cell(row, 25).value or "").startswith("="):
            values[f"Y{row}"] = format(float(pareto_x), ".17g") if numeric(pareto_x) else ""
        if str(ws.cell(row, 26).value or "").startswith("="):
            values[f"Z{row}"] = format(float(pareto_y), ".17g") if numeric(pareto_y) else ""
    # Upper X bound is =$E$4, or =MAX($E$4,MAX($V$6:$V$N)) when Pareto points exist.
    upper_x_formula = "=$E$4"
    upper_x_bound = max_x
    for row in range(6, ws.max_row + 1):
        cell_value = ws.cell(row, 16).value
        match = re.fullmatch(r"=MAX\(\$E\$4,MAX\(\$V\$6:\$V\$(\d+)\)\)", str(cell_value or ""))
        if match:
            pareto_xs = [
                float(cast("int | float", ws.cell(pareto_row, 22).value))
                for pareto_row in range(6, int(match.group(1)) + 1)
                if numeric(ws.cell(pareto_row, 22).value)
            ]
            upper_x_formula = str(cell_value)
            upper_x_bound = max([max_x, *pareto_xs])
            break
    boundary_values = {
        (16, "=$C$4"): min_x,
        (16, upper_x_formula): upper_x_bound,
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
                        rf'(<c\b(?=[^>]*\br="{re.escape(cell_ref)}")[^>]*>.*?<f(?:\s[^>]*)?>.*?</f>\s*)'
                        r"(?:<v(?:\s[^>]*)?>.*?</v>|<v(?:\s[^>]*)?/>)"
                        r"(\s*</c>)",
                        re.DOTALL,
                    )
                    text, count = pattern.subn(rf"\g<1><v>{value}</v>\g<2>", text, count=1)
                    if count != 1:
                        raise ValueError(f"Formula result cell not found: {cell_ref}")
                data = text.encode("utf-8")
            target_zip.writestr(item, data)
    temporary.replace(path)


def rebuild_sources_sheet(wb: openpyxl.Workbook, records: list[dict[str, Any]], local_status: str) -> None:
    if "Datenquellen" in wb.sheetnames:
        wb.remove(wb["Datenquellen"])
    ws = wb.create_sheet("Datenquellen")
    headers = [
        "Source ID",
        "Source / artifact",
        "URL / path",
        "Retrieved / as_of",
        "Records",
        "SHA-256",
        "Status",
        "Notes",
    ]
    widths = [18, 34, 78, 28, 12, 66, 24, 70]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    setup_sheet_title(
        ws,
        f"Datenquellen und Provenienz, Stand {RUN_DATE}",
        "Nicht geheime Quellen- und Laufmetadaten für die Excel-Aktualisierung",
        "API-Schlüssel werden nicht gespeichert. benchmark_source und transport_source bleiben in den Modelltabellen getrennt.",
        len(headers),
    )
    apply_header(ws, 5, headers)
    for row_number, record in enumerate(records, 6):
        for col, key in enumerate(
            ("source_id", "source", "url_or_path", "retrieved_or_as_of", "records", "sha256", "status", "notes"), 1
        ):
            ws.cell(row_number, col, record.get(key))
            ws.cell(row_number, col).alignment = Alignment(vertical="top", wrap_text=col in {2, 3, 6, 8})
    local_row = 6 + len(records)
    values = [
        "lmstudio",
        "LM Studio inventory",
        "<MODELLWURZEL>/model-list.json; <MODELLWURZEL>/gguf-liste.txt",
        RUN_DATE,
        None,
        None,
        "not updated",
        local_status,
    ]
    for col, value in enumerate(values, 1):
        ws.cell(local_row, col, value)
    ws.freeze_panes = "A6"
    ws.auto_filter.ref = f"A5:H{local_row}"


def rebuild_lmstudio_status(wb: openpyxl.Workbook, status: str) -> None:
    if "LM Studio Status" in wb.sheetnames:
        wb.remove(wb["LM Studio Status"])
    ws = wb.create_sheet("LM Studio Status")
    setup_sheet_title(
        ws,
        f"LM Studio-Bestand – Aktualisierungsstatus {RUN_DATE}",
        "Lokale Modelle werden nur aus einem aktuellen, nachvollziehbaren Inventory übernommen.",
        status,
        5,
    )
    apply_header(ws, 5, ["Prüfpunkt", "Status", "Pfad / Endpoint", "Ergebnis", "Konsequenz"])
    rows = [
        [
            "model-list.json",
            "not updated",
            "<MODELLWURZEL>/model-list.json",
            "Datei nicht vorhanden",
            "Vorheriger Workbook-Bestand bleibt unverändert",
        ],
        [
            "gguf-liste.txt",
            "not updated",
            "<MODELLWURZEL>/gguf-liste.txt",
            "Datei nicht vorhanden",
            "Keine neue Reconciliation",
        ],
        [
            "LM Studio API",
            "not updated",
            "http://localhost:1234/api/v1/models",
            "Endpoint nicht erreichbar",
            "Lokaler Bereich erhält PARTIAL_SUCCESS",
        ],
        [
            "Identity logic",
            "reference",
            "automation/refresh_workbook.py",
            "Aktive Identitäts- und Matching-Logik; lokale Inventur wird vom Refresh nicht verarbeitet",
            "Kein neuer lokaler Datensatz erzeugt",
        ],
    ]
    for row_number, values in enumerate(rows, 6):
        for col, value in enumerate(values, 1):
            ws.cell(row_number, col, value)
            ws.cell(row_number, col).alignment = Alignment(vertical="top", wrap_text=True)
    for col, width in enumerate([24, 18, 68, 36, 48], 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "A6"


def format_workbook_tables(
    wb: openpyxl.Workbook,
    cached_values: openpyxl.Workbook | None = None,
) -> None:
    """Apply the numeric, USD, date, and thin-grid presentation contract."""
    from datetime import date

    from openpyxl.utils.datetime import from_excel

    thin = Side(style="thin", color="B7B7B7")
    table_border = Border(left=thin, right=thin, top=thin, bottom=thin)
    decimal_format = "#,##0.0"
    integer_format = "#,##0"
    percentage_format = "0.0%"
    date_format = "YYYY-MM-DD"
    currency_format_2 = currency_number_format(0)
    currency_format_3 = currency_number_format(0.01)
    currency_format_6 = currency_number_format(0.0001)
    table_specs: dict[str, tuple[int, int, int, int]] = {
        "whichllm - local Bench": (12, 22, 8, 8),
        "Benchmarks": (22, 34, 5, 5),
        "Vergleich Marktplätze": (4, 910, 23, 23),
        "Kostenprofil OpenRouter": (7, 10, 10, 10),
        "Datenquellen": (5, 11, 8, 8),
        "LM Studio Status": (5, 9, 5, 5),
    }

    def header_kind(header: object) -> str:
        text = str(header or "").strip().lower()
        if any(token in text for token in ("_chart_y", "_axis_bound_y", "_pareto_y")):
            return "decimal"
        if any(token in text for token in ("_chart_x", "_axis_bound_x", "_pareto_x")):
            return "currency"
        if text in {"#", "nr.", "laufende nummer"}:
            return "integer"
        if any(token in text for token in ("kontext", "context")):
            return "integer"
        if any(token in text for token in ("retrieved", "as_of", "release", "created", "published")):
            return "date"
        if any(token in text for token in ("anteil", "%", "percent", "share")):
            return "percentage"
        if any(
            token in text
            for token in (
                "model",
                "identity",
                "identität",
                "creator",
                "slug",
                "source",
                "status",
                "label",
                "notes",
                "name",
                "variant",
                "beschreibung",
                "category",
                "kategorie",
                "metric",
            )
        ):
            return "text"
        if any(token in text for token in ("$", "kosten", "cost", "price", "preis", "adjustment")):
            return "currency"
        return "decimal"

    def cached_value(sheet_name: str, coordinate: str) -> object:
        if cached_values is None or sheet_name not in cached_values.sheetnames:
            return None
        try:
            return cached_values[sheet_name][coordinate].value
        except (KeyError, ValueError):
            return None

    def excel_date(value: int | float) -> datetime:
        if abs(float(value)) >= 100_000_000:
            return datetime.fromtimestamp(float(value), UTC).replace(tzinfo=None)
        converted = from_excel(float(value))
        if isinstance(converted, datetime):
            return converted
        return datetime.combine(converted, datetime.min.time())

    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = True
        # The source workbook contains formatting-only cells far beyond the
        # actual tables. Format populated numeric cells without expanding them.
        for cell in ws._cells.values():
            if is_numeric_cell_value(cell.value):
                cell.number_format = decimal_format
            elif isinstance(cell.value, str) and not cell.value.startswith("="):
                cell.number_format = "General"

        if ws.title == "AA Intelligence vs OR Kosten":
            header_row = 5
            main_last_row = max(
                (
                    cast(int, cell.row)
                    for cell in ws._cells.values()
                    if cell.column == 1 and is_numeric_cell_value(cell.value)
                ),
                default=header_row,
            )
            format_last_row = max(
                (cell.row for cell in ws._cells.values() if cell.value is not None and cell.row > header_row),
                default=main_last_row,
            )
            format_max_col, border_max_col, border_last_row = 39, 13, main_last_row
        else:
            spec = table_specs.get(ws.title)
            if spec is None:
                continue
            header_row, default_last_row, format_max_col, border_max_col = spec
            format_last_row = default_last_row
            if ws.auto_filter.ref:
                try:
                    _, filter_header_row, filter_max_col, filter_last_row = cast(
                        "tuple[int, int, int, int]", range_boundaries(ws.auto_filter.ref)
                    )
                    if filter_header_row == header_row:
                        format_last_row = filter_last_row
                        format_max_col = filter_max_col
                        if ws.title == "Kostenprofil OpenRouter":
                            format_last_row = max(default_last_row, filter_last_row)
                except ValueError:
                    pass
            border_last_row = format_last_row

        # Thin internal and external table grid, limited to actual visible
        # table columns (the chart's hidden helpers deliberately get no borders).
        for row in range(header_row, border_last_row + 1):
            for col in range(1, border_max_col + 1):
                ws.cell(row, col).border = table_border

        for col in range(1, format_max_col + 1):
            kind = header_kind(ws.cell(header_row, col).value)
            for row in range(header_row + 1, format_last_row + 1):
                cell = ws.cell(row, col)
                value = cell.value
                is_formula = isinstance(value, str) and value.startswith("=")
                if value is None:
                    continue
                if isinstance(value, str) and not is_formula:
                    cell.number_format = "General"
                    continue
                cached = cached_value(ws.title, cell.coordinate) if is_formula else None
                if is_formula and isinstance(cached, str):
                    cell.number_format = "General"
                    continue
                if kind == "text":
                    cell.number_format = "General"
                    continue
                if kind == "date":
                    if is_numeric_cell_value(value):
                        cast(Any, cell).value = excel_date(value)
                    if isinstance(cell.value, (datetime, date)) or isinstance(cached, (datetime, date)):
                        cell.number_format = date_format
                    elif is_formula and is_numeric_cell_value(cached):
                        cell.number_format = date_format
                    elif is_formula:
                        cell.number_format = "General"
                elif kind == "integer":
                    if is_numeric_cell_value(value) or is_formula:
                        cell.number_format = integer_format
                elif kind == "percentage":
                    if is_numeric_cell_value(value) or is_formula:
                        cell.number_format = percentage_format
                elif kind == "currency":
                    if is_numeric_cell_value(value):
                        cell.number_format = currency_number_format(value)
                    elif is_formula:
                        if is_numeric_cell_value(cached):
                            cell.number_format = currency_number_format(cached)
                        elif cell.number_format not in {currency_format_2, currency_format_3, currency_format_6}:
                            cell.number_format = currency_format_2
                elif is_numeric_cell_value(value) or is_formula:
                    cell.number_format = decimal_format

        if ws.title == "AA Intelligence vs OR Kosten":
            # The x-axis controls use the chart's scaled USD cost unit.
            for cell_ref in ("C4", "E4"):
                ws[cell_ref].number_format = currency_number_format(ws[cell_ref].value)
                ws[cell_ref].border = table_border
            for cell_ref in ("G4", "I4"):
                ws[cell_ref].number_format = decimal_format
                ws[cell_ref].border = table_border


def _validate_run_date(value: str) -> str:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        raise ValueError(f"Expected --run-date as YYYY-MM-DD, got {value!r}")
    return value


def _default_source_workbook(root: Path, compact: str | None = None) -> Path:
    """Newest dated working copy before the run date; never the run's own output."""
    workbook_dir = root / "workbook"
    pattern = re.compile(r"Preisvergleich OpenCode Go\+Zen, Marktplätze_aktualisiert_(\d{8})(?:_v(\d+))?\.xlsx$")
    candidates: list[tuple[str, int, Path]] = []
    for path in workbook_dir.glob("Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_*.xlsx"):
        match = pattern.match(path.name)
        if match and match.group(1) != compact:
            candidates.append((match.group(1), int(match.group(2) or 0), path))
    if not candidates:
        return workbook_dir / "Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx"
    return max(candidates, key=lambda item: (item[0], item[1], item[2].name))[2]


_VERSION_SUFFIX_RE = re.compile(r"^(?P<stem>.*?)(?:_v(?P<version>\d+))?$")


def _next_free_path(path: Path) -> Path:
    """First free name: the path itself, otherwise the next free _v<n> variant.

    A repeated run on the same day must never overwrite the earlier workbook:
    the dated default name carries a _v<n> suffix and is incremented instead.
    """
    if not path.exists():
        return path
    match = _VERSION_SUFFIX_RE.match(path.stem)
    stem = match.group("stem") if match else path.stem
    version = int(match.group("version")) if match and match.group("version") else 1
    while True:
        version += 1
        candidate = path.with_name(f"{stem}_v{version}{path.suffix}")
        if not candidate.exists():
            return candidate


def resolve_paths(
    root: Path,
    workbook: Path | None,
    output: Path | None,
    backup: Path | None,
    data_dir: Path | None,
    report: Path | None,
    run_date: str,
) -> dict[str, Any]:
    """Resolve CLI paths; the source workbook must never be overwritten."""
    root = Path(root).expanduser()
    run_date = _validate_run_date(str(run_date))
    compact = run_date.replace("-", "")
    workbook_path = Path(workbook).expanduser() if workbook is not None else _default_source_workbook(root, compact)
    output_path = (
        Path(output).expanduser()
        if output is not None
        else _next_free_path(
            root / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktpl\u00e4tze_aktualisiert_{compact}_v2.xlsx"
        )
    )
    backup_path = (
        Path(backup).expanduser()
        if backup is not None
        else _next_free_path(
            root / "workbook" / f"Preisvergleich OpenCode Go+Zen, Marktpl\u00e4tze.backup_{compact}.xlsx"
        )
    )
    data_dir_path = Path(data_dir).expanduser() if data_dir is not None else root / "data"
    report_path = (
        Path(report).expanduser()
        if report is not None
        else root / "analysis" / "openrouter_token_profile_explorer_20260630_20261210.json"
    )
    workbook_resolved = workbook_path.resolve()
    for label, candidate in (("--output", output_path), ("--backup", backup_path)):
        if candidate.resolve() == workbook_resolved:
            raise ValueError(f"{label} must not overwrite the source workbook")
    if output is not None and output_path.exists():
        raise ValueError(f"{output_path.name} already exists; pass a new --output instead of overwriting it")
    return {
        "root": root,
        "workbook": workbook_path,
        "output": output_path,
        "backup": backup_path,
        "data_dir": data_dir_path,
        "report": report_path,
        "run_date": run_date,
        "compact": compact,
    }


def _apply_paths(resolved: dict[str, Any]) -> None:
    global ROOT, WORKBOOK, RUN_DATE, BACKUP, UPDATED, OUTPUT, DATA_DIR, LOG_REPORT
    ROOT = resolved["root"]
    WORKBOOK = resolved["workbook"]
    RUN_DATE = resolved["run_date"]
    BACKUP = resolved["backup"]
    UPDATED = resolved["output"]
    OUTPUT = resolved["output"]
    DATA_DIR = resolved["data_dir"]
    LOG_REPORT = resolved["report"]


def _display_path(path: Path) -> str:
    """Show only repository-relative paths so console output never leaks home dirs."""
    try:
        return str(Path(path).relative_to(Path(ROOT).resolve()))
    except ValueError:
        return Path(path).name


def build_parser() -> argparse.ArgumentParser:
    default_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Refresh the monthly price/benchmark workbook.")
    parser.add_argument("--root", type=Path, default=default_root, help="Repository root.")
    parser.add_argument("--workbook", type=Path, default=None, help="Source workbook (never overwritten).")
    parser.add_argument(
        "--output", type=Path, default=None, help="New dated target workbook to create (must not exist)."
    )
    parser.add_argument(
        "--backup", type=Path, default=None, help="Optional byte-identical backup copy of the source workbook."
    )
    parser.add_argument("--data-dir", dest="data_dir", type=Path, default=None, help="Snapshot data directory.")
    parser.add_argument("--report", type=Path, default=None, help="Cost-profile report JSON.")
    parser.add_argument(
        "--run-date", dest="run_date", default=datetime.now().strftime("%Y-%m-%d"), help="Run date as YYYY-MM-DD."
    )
    parser.add_argument("--offline", action="store_true", help="Use local snapshots from --data-dir; no HTTP requests.")
    parser.add_argument(
        "--dry-run", dest="dry_run", action="store_true", help="Only check paths and print the plan; write nothing."
    )
    return parser


def _find_latest_snapshot(data_dir: Path, patterns: tuple[str, ...]) -> Path:
    candidates: list[Path] = []
    for pattern in patterns:
        candidates.extend(path for path in data_dir.rglob(pattern) if path.is_file())
    if not candidates:
        raise FileNotFoundError(f"No offline snapshot matching {patterns[0]} found in {_display_path(data_dir)}")
    return max(candidates, key=lambda path: (path.stat().st_mtime, path.name))


def _load_snapshot(path: Path) -> tuple[Any, dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload.get("data"), payload.get("meta") or {}


def _resolve_report_input(data_dir: Path, input_name: str) -> Path:
    """Find a cost-profile input by name; older reports omit the subdirectory."""
    direct = data_dir / input_name
    if direct.is_file():
        return direct
    matches = [path for path in data_dir.rglob(Path(input_name).name) if path.is_file()]
    if matches:
        return matches[0]
    raise FileNotFoundError(f"Cost-profile input not found: {_display_path(direct)}")


def run(args: argparse.Namespace | None = None) -> dict[str, Any]:
    """Execute the refresh in the original order; --dry-run stops before any write."""
    if args is None:
        args = build_parser().parse_args()
    resolved = resolve_paths(
        args.root, args.workbook, args.output, args.backup, args.data_dir, args.report, args.run_date
    )
    _apply_paths(resolved)
    compact = resolved["compact"]
    if args.dry_run:
        plan = {
            "dry_run": True,
            "offline": bool(args.offline),
            "run_date": RUN_DATE,
            "root": _display_path(ROOT),
            "workbook": _display_path(WORKBOOK),
            "workbook_exists": WORKBOOK.exists(),
            "output": _display_path(UPDATED),
            "output_exists": UPDATED.exists(),
            "backup": _display_path(BACKUP),
            "backup_exists": BACKUP.exists(),
            "data_dir": _display_path(DATA_DIR),
            "data_dir_exists": DATA_DIR.exists(),
            "report": _display_path(LOG_REPORT),
            "report_exists": LOG_REPORT.exists(),
            "writes": [],
            "steps": [
                "resolve paths and check the source workbook exists",
                "copy byte-identical backup (if missing) and workbook to dated output",
                "fetch API snapshots or load local snapshots when --offline",
                "load the cost-profile report",
                "rebuild sheets, charts, sources and LM Studio status",
                "save output and add chart formula result caches",
            ],
        }
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return plan
    if not WORKBOOK.exists():
        raise FileNotFoundError(f"Source workbook not found: {_display_path(WORKBOOK)}")
    if not LOG_REPORT.exists():
        raise FileNotFoundError(f"Cost-profile report not found: {_display_path(LOG_REPORT)}")
    if not BACKUP.exists():
        shutil.copy2(WORKBOOK, BACKUP)
    shutil.copy2(WORKBOOK, UPDATED)

    if args.offline:
        aa_path = _find_latest_snapshot(
            DATA_DIR, ("artificial-analysis-free-snapshot-*.json", "artificial-analysis-models-*.json")
        )
        or_path = _find_latest_snapshot(DATA_DIR, ("openrouter-models-snapshot-*.json",))
        aa_rows, aa_meta = _load_snapshot(aa_path)
        or_models, or_meta = _load_snapshot(or_path)
    else:
        aa_rows, aa_meta = fetch_aa()
        or_models, or_meta = fetch_openrouter_models()
        aa_path = save_snapshot(f"artificial-analysis-free-snapshot-{compact}.json", aa_meta, aa_rows)
        or_path = save_snapshot(f"openrouter-models-snapshot-{compact}.json", or_meta, or_models)
    report = json.loads(LOG_REPORT.read_text(encoding="utf-8"))

    wb = openpyxl.load_workbook(UPDATED)
    for sheet_name in ("OpenCode Zen", "OpenAI_ChatGPT", "OpenRouter Free", "OpenRouter Modelle"):
        if sheet_name in wb.sheetnames:
            wb.remove(wb[sheet_name])
    cost_profile = report["weighted_cost_profile"]
    build_cost_profile(wb, report)
    comparison_stats = rebuild_comparison_v2(wb, aa_rows, aa_meta, or_models, or_meta)
    or_count = comparison_stats["or_costed_short"]
    chart_stats = rebuild_aa_intelligence_cost_chart(wb)
    local_status = (
        "Inventory paths and LM Studio API are unavailable in this run; local sheet was intentionally not overwritten."
    )
    billing = report.get("billing_reconciliation", {})
    records = [
        {
            "source_id": "aa",
            "source": "Artificial Analysis Free Language Models API",
            "url_or_path": AA_URL,
            "retrieved_or_as_of": aa_meta["retrieved_at_utc"],
            "records": len(aa_rows),
            "sha256": sha256_path(aa_path),
            "status": "primary",
            "notes": f"{aa_meta['pages']} pages; has_more_final={aa_meta['has_more_final']}; index_version={aa_meta['intelligence_index_version']}",
        },
        {
            "source_id": "openrouter-models",
            "source": "OpenRouter model catalog",
            "url_or_path": OR_MODELS_URL,
            "retrieved_or_as_of": or_meta["retrieved_at_utc"],
            "records": len(or_models),
            "sha256": sha256_path(or_path),
            "status": "primary for OR prices",
            "notes": f"{or_count} short-context models with numeric input/output prices",
        },
        {
            "source_id": "openrouter-log",
            "source": "OpenRouter activity log",
            "url_or_path": report["input"],
            "retrieved_or_as_of": report["date_range"]["max"],
            "records": report["row_count"],
            "sha256": sha256_path(_resolve_report_input(DATA_DIR, str(report["input"]))),
            "status": "cost-profile input",
            "notes": f"cost_total={cost_profile['actual_cost_reconciliation']['observed_total_cost_usd']:.6f} USD; user-reported account total={billing.get('provided_account_consumption_usd', 0.0):.2f} USD; status={billing.get('status', 'unverified')}",
        },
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
    summary = {
        "dry_run": False,
        "offline": bool(args.offline),
        "updated": _display_path(UPDATED),
        "backup": _display_path(BACKUP),
        "aa_records": len(aa_rows),
        "or_models": len(or_models),
        "or_priced_short": or_count,
        "comparison": comparison_stats,
        "intelligence_chart_rows": chart_stats["intelligence_rows"],
        "pareto_rows": comparison_stats["pareto_rows"],
        "pareto_free_rows": comparison_stats["pareto_free_rows"],
        "local_status": "not updated",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main() -> dict[str, Any]:
    return run()


if __name__ == "__main__":
    main()
