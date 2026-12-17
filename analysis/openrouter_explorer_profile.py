from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable, Mapping
from datetime import date, datetime
from pathlib import Path
from typing import Any

METRIC_PROMPT = "prompt"
METRIC_CACHED = "cached"
METRIC_COMPLETION = "completion"
METRIC_REASONING = "reasoning"
METRIC_COST = "cost"
METRIC_TOTAL = "total"
METRIC_REQUESTS = "requests"
ANALYTICS_QUERY_URL = "https://openrouter.ai/api/v1/analytics/query"
MANAGEMENT_KEY_ENV = "OPENROUTER_MANAGEMENT_KEY"
CORE_METRICS = (METRIC_PROMPT, METRIC_CACHED, METRIC_COMPLETION, METRIC_REASONING, METRIC_COST)

KIND_ALIASES = {
    "prompt": METRIC_PROMPT,
    "input": METRIC_PROMPT,
    "tokens_prompt": METRIC_PROMPT,
    "prompt_tokens": METRIC_PROMPT,
    "cached": METRIC_CACHED,
    "cache": METRIC_CACHED,
    "cached_tokens": METRIC_CACHED,
    "tokens_cached": METRIC_CACHED,
    "completion": METRIC_COMPLETION,
    "output": METRIC_COMPLETION,
    "tokens_completion": METRIC_COMPLETION,
    "completion_tokens": METRIC_COMPLETION,
    "reasoning": METRIC_REASONING,
    "reasoning_tokens": METRIC_REASONING,
    "tokens_reasoning": METRIC_REASONING,
    "cost": METRIC_COST,
    "costs": METRIC_COST,
    "total_cost": METRIC_COST,
    "total_costs": METRIC_COST,
    "total_usage": METRIC_COST,
    "usage": METRIC_COST,
    "total": METRIC_TOTAL,
    "tokens_total": METRIC_TOTAL,
    "total_tokens": METRIC_TOTAL,
    "request_count": METRIC_REQUESTS,
    "request_counts": METRIC_REQUESTS,
    "requests": METRIC_REQUESTS,
    "request": METRIC_REQUESTS,
}

REQUESTS_VARIANT_MAPPING = (
    "API-Variante free -> Explorer-Variante 'free' (bei Katalog-ID mit ':free'-Suffix bevorzugt), "
    "API-Variante standard -> 'standard'. Fehlt der primaere Variantenschluessel fuer Monat/Modell, "
    "wird ersatzweise die andere Explorer-Variante (standard/free) versucht; primaere Treffer haben "
    "Vorrang. Der Explorer-Bestand fuehrt ueberwiegend 'standard', daher kann freie API-Last auf "
    "'standard'-Schluessel fallen."
)

_GENERIC_IDENTITY_TOKENS = {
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
_EFFORT_TOKENS = {
    "minimal",
    "minimum",
    "low",
    "medium",
    "med",
    "high",
    "xhigh",
    "max",
    "maximum",
    "reasoning",
    "thinking",
    "nonreasoning",
    "nonthinking",
    "min",
    "none",
}
_DATE8_RE = re.compile(r"20\d{6}(?!\d)")

STANDARD_TASK_SOURCE = (
    "analysis/openrouter_token_profile_since_20260602_20261013.json: "
    "weighted_cost_profile.profiles.*.average_tokens_per_task.input_uncached "
    "(als Standard-Aufgabengroesse uebernommen, weil die Explorer-Aggregate keine Request-Anzahl enthalten)"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a token/cost profile from OpenRouter Explorer monthly aggregate CSVs."
    )
    parser.add_argument("--prompt", type=Path, default=None, help="CSV mit tokens_prompt je Monat/Modell/Variante.")
    parser.add_argument("--cached", type=Path, default=None, help="CSV mit cached_tokens je Monat/Modell/Variante.")
    parser.add_argument(
        "--completion", type=Path, default=None, help="CSV mit tokens_completion je Monat/Modell/Variante."
    )
    parser.add_argument(
        "--reasoning", type=Path, default=None, help="CSV mit reasoning_tokens je Monat/Modell/Variante."
    )
    parser.add_argument(
        "--cost", type=Path, default=None, help="CSV mit total_usage (Kosten) je Monat/Modell/Variante."
    )
    parser.add_argument(
        "--total",
        type=Path,
        default=None,
        help="Optionale CSV mit tokens_total, nur fuer eine Konsistenznotiz, nicht fuer die Rechnung.",
    )
    parser.add_argument("--json", type=Path, default=None)
    parser.add_argument("--markdown", type=Path, default=None)
    parser.add_argument(
        "--fetch-requests",
        action="store_true",
        help="Request-zaehlungen aus der OpenRouter-Analytics-API abrufen (Management-Key, kein Loggen).",
    )
    parser.add_argument("--start", default="2026-06-30T00:00:00Z", help="time_range.start (ISO) fuer --fetch-requests.")
    parser.add_argument("--end", default="2026-12-10T23:59:59Z", help="time_range.end (ISO) fuer --fetch-requests.")
    parser.add_argument("--requests-out", type=Path, default=None, help="Zieldatei der abgerufenen Requests-CSV.")
    parser.add_argument(
        "--requests-csv",
        type=Path,
        default=None,
        help="Requests-CSV (date__month,model,variant,request_count) fuer das request-gewichtete Profil.",
    )
    parser.add_argument(
        "--catalog",
        type=Path,
        default=None,
        help="OpenRouter-Katalog-Snapshot (JSON); Default: neueste data/openrouter-models-snapshot-*.json.",
    )
    parser.add_argument(
        "--billing-total",
        type=float,
        default=116.0,
        help="Extern belegter Kontenverbrauch in USD fuer den Exportzeitraum (Default 116.0).",
    )
    parser.add_argument(
        "--std-without",
        type=float,
        default=13068.891745602165,
        help="Uncached Tokens je Standard-Aufgabe ohne Cache (Default aus dem Tokenprofil seit 2026-06-02).",
    )
    parser.add_argument(
        "--std-with",
        type=float,
        default=7120.892116182573,
        help="Uncached Tokens je Standard-Aufgabe mit Cache (Default aus dem Tokenprofil seit 2026-06-02).",
    )
    args = parser.parse_args()
    build_required = ("prompt", "cached", "completion", "reasoning", "cost", "json", "markdown")
    missing = [name for name in build_required if getattr(args, name) is None]
    if args.fetch_requests:
        if args.requests_out is None:
            parser.error("--requests-out ist mit --fetch-requests erforderlich")
        if missing and len(missing) < len(build_required):
            parser.error("--fetch-requests mit unvollstaendigen Profil-Argumenten; fehlend: " + ", ".join(missing))
    elif missing:
        parser.error("fehlende Argumente fuer den Profil-Lauf: " + ", ".join(missing))
    return args


def _clean_number_text(text: str) -> str:
    return text.replace(" ", "").replace("\t", "").replace("'", "").replace('"', "")


def parse_cost_parts(parts: list[str]) -> float:
    """Parse a German decimal-comma cost that csv.reader may have split at the comma.

    Raises ValueError for empty or non-finite values so callers can count the
    failure in data_quality instead of silently treating it as zero.
    """
    if not parts:
        raise ValueError("empty cost value")
    cleaned = [part for part in (_clean_number_text(part) for part in parts) if part != ""]
    if not cleaned:
        raise ValueError("empty cost value")
    text = ",".join(cleaned)
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        if text.count(",") > 1:
            head, _, tail = text.rpartition(",")
            text = head.replace(",", "") + "." + tail
        else:
            text = text.replace(",", ".")
    elif text.count(".") > 1:
        text = text.replace(".", "")
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"invalid cost value: {parts!r}") from None
    if not math.isfinite(value):
        raise ValueError(f"non-finite cost value: {parts!r}")
    return value


def parse_token_value(text: str) -> int:
    """Parse an integer token count, supporting German thousand dots (``1.081.271``).

    Raises ValueError for empty, negative, non-finite or non-numeric values so
    callers can count the failure in data_quality.
    """
    cleaned = _clean_number_text(str(text))
    if not cleaned:
        raise ValueError("empty token value")
    if "," in cleaned:
        if cleaned.count(",") > 1:
            cleaned = cleaned.replace(".", "").replace(",", "")
        else:
            cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "." in cleaned:
        cleaned = cleaned.replace(".", "")
    try:
        value = float(cleaned)
    except ValueError:
        raise ValueError(f"invalid token value: {text!r}") from None
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"invalid token value: {text!r}")
    return int(value)


def _normalize_kind(kind: str) -> str:
    normalized = str(kind).strip().lower()
    canonical = KIND_ALIASES.get(normalized)
    if canonical is None:
        raise ValueError(f"unknown metric kind: {kind!r}")
    return canonical


def _valid_month(text: str) -> str | None:
    cleaned = text.strip().strip("'\"")
    try:
        return date.fromisoformat(cleaned).isoformat()
    except ValueError:
        match = re.fullmatch(r"(\d{4})-(\d{2})", cleaned)
        if match is None:
            return None
        try:
            return date(int(match.group(1)), int(match.group(2)), 1).isoformat()
        except ValueError:
            return None


def _is_header_row(row: list[str]) -> bool:
    if not row:
        return False
    first = row[0].strip().strip("'\"").lower()
    second = row[1].strip().strip("'\"").lower() if len(row) > 1 else ""
    return first in {"date__month", "date", "month"} or second == "model"


def _load_metric_detailed(path: Path | str, kind: str) -> tuple[dict[tuple[str, str, str], float | int], int]:
    canonical = _normalize_kind(kind)
    values: dict[tuple[str, str, str], float | int] = {}
    parse_failures = 0
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        first_row = True
        for row in reader:
            if first_row:
                first_row = False
                if _is_header_row(row):
                    continue
            if not row or all(cell.strip() == "" for cell in row):
                continue
            if len(row) < 3:
                parse_failures += 1
                continue
            month = _valid_month(row[0])
            model = row[1].strip()
            variant = row[2].strip()
            if month is None or not model:
                continue
            key = (month, model, variant)
            if len(row) < 4:
                parse_failures += 1
                values.setdefault(key, 0.0 if canonical == METRIC_COST else 0)
                continue
            try:
                if canonical == METRIC_COST:
                    value: float | int = parse_cost_parts(row[3:])
                elif len(row) == 4:
                    value = parse_token_value(row[3])
                else:
                    value = parse_token_value(",".join(row[3:]))
            except ValueError:
                parse_failures += 1
                value = 0.0 if canonical == METRIC_COST else 0
            values[key] = values.get(key, 0) + value
    return values, parse_failures


def load_metric(path: Path | str, kind: str) -> dict[tuple[str, str, str], float | int]:
    """Load one Explorer metric CSV keyed by (month, model, variant), summing duplicates."""
    values, _parse_failures = _load_metric_detailed(path, kind)
    return values


def _read_registry_environment_value(hive_name: str, subkey: str) -> str | None:
    try:
        import winreg
    except ImportError:
        return None
    try:
        with winreg.OpenKey(getattr(winreg, hive_name), subkey) as handle:
            value, _value_type = winreg.QueryValueEx(handle, MANAGEMENT_KEY_ENV)
    except OSError:
        return None
    text = str(value).strip()
    return text or None


def _read_user_environment_value() -> str | None:
    return _read_registry_environment_value("HKEY_CURRENT_USER", r"Environment")


def _read_machine_environment_value() -> str | None:
    return _read_registry_environment_value(
        "HKEY_LOCAL_MACHINE",
        r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
    )


def resolve_management_key(
    environ: Mapping[str, str] | None = None,
    machine_reader: Callable[[], str | None] | None = None,
    user_reader: Callable[[], str | None] | None = None,
) -> str:
    """Resolve the management key: process env, then Windows user scope (HKCU), then machine scope (HKLM).

    User scope precedes machine scope because Windows lets user variables override machine ones.
    Never log or return anything but the resolved value to the caller.
    """
    env = os.environ if environ is None else environ
    value = str(env.get(MANAGEMENT_KEY_ENV) or "").strip()
    if value:
        return value
    user = user_reader if user_reader is not None else _read_user_environment_value
    value = str(user() or "").strip()
    if value:
        return value
    machine = machine_reader if machine_reader is not None else _read_machine_environment_value
    value = str(machine() or "").strip()
    if value:
        return value
    raise RuntimeError(
        f"{MANAGEMENT_KEY_ENV} fehlt in Prozessumgebung, Windows-User-Scope (HKCU\\Environment) "
        "und Windows-Machine-Scope "
        "(HKLM SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Environment); "
        "Management-Key im User- oder Machine-Scope setzen und den Prozess neu starten."
    )


def parse_analytics_rows(payload: Any) -> list[dict[str, Any]]:
    """Parse an analytics/query payload (data -> data rows + metadata); truncated responses are an error."""
    if not isinstance(payload, dict):
        raise ValueError("analytics payload is not a JSON object")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ValueError("analytics payload has no data object")
    metadata = data.get("metadata")
    if isinstance(metadata, dict) and metadata.get("truncated"):
        raise ValueError(
            "analytics response truncated (metadata.truncated=true); limit/zeitraum anpassen statt still zu kuerzen"
        )
    rows = data.get("data")
    if not isinstance(rows, list):
        raise ValueError("analytics payload has no data.data row list")
    parsed: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"analytics row {index} is not an object")
        for field in ("date__month", "model", "variant", "request_count"):
            if field not in row:
                raise ValueError(f"analytics row {index} missing field {field!r}")
        month = str(row["date__month"]).strip()
        model = str(row["model"]).strip()
        variant = str(row["variant"]).strip()
        raw_count = row["request_count"]
        if isinstance(raw_count, bool):
            raise ValueError(f"analytics row {index} has invalid request_count")
        try:
            count = int(raw_count)
        except (TypeError, ValueError):
            raise ValueError(f"analytics row {index} has invalid request_count") from None
        if count < 0:
            raise ValueError(f"analytics row {index} has negative request_count")
        if not month or not model:
            # The API emits one placeholder row with empty model and count 0; dropping it loses nothing.
            if not model and month and count == 0:
                continue
            raise ValueError(f"analytics row {index} has empty month or model")
        parsed.append({"date__month": month, "model": model, "variant": variant, "request_count": count})
    return parsed


def fetch_request_counts(
    start: str,
    end: str,
    *,
    api_key: str | None = None,
    timeout: float = 90,
) -> list[dict[str, Any]]:
    """POST one monthly request_count query; HTTP errors are reported by status code only."""
    key = str(api_key or "").strip() or resolve_management_key()
    body = {
        "metrics": ["request_count"],
        "dimensions": ["model", "variant"],
        "granularity": "month",
        "time_range": {"start": start, "end": end},
        "limit": 1000,
    }
    request = urllib.request.Request(
        ANALYTICS_QUERY_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        # ANALYTICS_QUERY_URL is a trusted module constant (https), no user input.
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            raw = response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"OpenRouter analytics query failed with HTTP {exc.code}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"OpenRouter analytics query failed: network error ({exc.reason})") from None
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("OpenRouter analytics query returned invalid JSON") from None
    return parse_analytics_rows(payload)


def save_requests_csv(rows: Iterable[Mapping[str, Any]], path: Path | str) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["date__month", "model", "variant", "request_count"])
        for row in rows:
            writer.writerow([row["date__month"], row["model"], row["variant"], row["request_count"]])
    return target


def default_catalog_path(root: Path | None = None) -> Path | None:
    base = Path(__file__).resolve().parents[1] if root is None else Path(root)
    candidates = sorted((base / "data").glob("openrouter-models-snapshot-*.json"))
    return candidates[-1] if candidates else None


def load_catalog_models(path: Path | str) -> list[dict[str, Any]]:
    payload = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    rows: Any = None
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict) and isinstance(payload.get("data"), list):
        rows = payload["data"]
    elif isinstance(payload, dict) and isinstance(payload.get("models"), list):
        rows = payload["models"]
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError(f"catalog snapshot has no model list: {Path(path).name}")
    return list(rows)


def _date8_to_mmdd(text: str) -> str:
    return _DATE8_RE.sub(lambda match: match.group(0)[4:], text)


def _strip_variant_suffix(text: str) -> str:
    return text.split(":", 1)[0]


def normalize_model_identity(value: Any) -> str:
    text = str(value or "").strip().lower()
    if ": " in text:
        text = text.split(": ", 1)[1]
    if "/" in text:
        text = text.split("/", 1)[-1]
    text = _date8_to_mmdd(text)
    tokens = re.findall(r"[a-z]+|\d+", text)
    return "".join(token for token in tokens if token not in _GENERIC_IDENTITY_TOKENS and token not in _EFFORT_TOKENS)


def _display_name_candidates(name: Any) -> list[str]:
    raw = str(name or "").strip()
    ordered: list[str] = []

    def add(candidate: str) -> None:
        cleaned = candidate.strip()
        if cleaned and cleaned not in ordered:
            ordered.append(cleaned)

    def without_free_suffix(candidate: str) -> str:
        return re.sub(r"\s*\(free\)\s*$", "", candidate, flags=re.IGNORECASE).strip()

    if ": " in raw:
        rest = raw.split(": ", 1)[1]
        add(without_free_suffix(rest))
        add(rest)
    add(without_free_suffix(raw))
    add(raw)
    return ordered


def _variant_candidates(primary: str, models: Iterable[Mapping[str, Any]]) -> list[str]:
    candidates: list[str] = []

    def add(candidate: str) -> None:
        if candidate and candidate not in candidates:
            candidates.append(candidate)

    add(primary)
    if any(str(model.get("id") or "").lower().endswith(":free") for model in models):
        add("free")
    add("standard")
    add("free")
    return candidates


def join_requests(
    api_counts: Mapping[tuple[str, str, str], float | int],
    explorer_keys: Iterable[tuple[str, str, str]],
    catalog_models: Iterable[Mapping[str, Any]] | None,
) -> tuple[dict[tuple[str, str, str], int], dict[str, int]]:
    """Join API (month, slug, variant) counts onto Explorer keys; multiple API rows on one key sum up."""
    models = [dict(model) for model in (catalog_models or [])]
    key_set = set(explorer_keys)

    catalog_index: dict[str, list[int]] = {}
    for idx, model in enumerate(models):
        index_keys: set[str] = set()
        for field in ("id", "canonical_slug"):
            raw = str(model.get(field) or "").strip()
            if not raw:
                continue
            for candidate in (
                raw,
                _strip_variant_suffix(raw),
                _date8_to_mmdd(raw),
                _date8_to_mmdd(_strip_variant_suffix(raw)),
            ):
                if candidate:
                    index_keys.add(candidate)
        for candidate in index_keys:
            catalog_index.setdefault(candidate, []).append(idx)

    def catalog_pool(slug: str, primary_variant: str) -> list[int]:
        base_slug = _strip_variant_suffix(slug.strip())
        exact: list[int] = []
        transformed: list[int] = []
        for candidate, bucket in ((base_slug, exact), (_date8_to_mmdd(base_slug), transformed)):
            for idx in catalog_index.get(candidate, []):
                if idx not in exact and idx not in transformed:
                    bucket.append(idx)

        def rank(idx: int) -> tuple[int, int, int]:
            is_free_id = str(models[idx].get("id") or "").lower().endswith(":free")
            variant_match = (primary_variant == "free" and is_free_id) or (primary_variant != "free" and not is_free_id)
            return (0 if variant_match else 1, 0 if idx in exact else 1, idx)

        return sorted(exact + transformed, key=rank)

    normalized_index: dict[tuple[str, str], list[tuple[str, str, str]]] = {}
    for key in sorted(key_set):
        normalized_index.setdefault((key[0], normalize_model_identity(key[1])), []).append(key)

    def catalog_key(month: str, slug: str, primary_variant: str) -> tuple[str, str, str] | None:
        for idx in catalog_pool(slug, primary_variant):
            model = models[idx]
            for display in _display_name_candidates(model.get("name")):
                for variant in _variant_candidates(primary_variant, [model]):
                    candidate = (month, display, variant)
                    if candidate in key_set:
                        return candidate
        return None

    def fallback_key(month: str, slug: str) -> tuple[str, str, str] | None:
        # Literal spec: match only on exactly one Explorer key in that month.
        candidates = normalized_index.get((month, normalize_model_identity(slug)), [])
        return candidates[0] if len(candidates) == 1 else None

    matched: dict[tuple[str, str, str], int] = {}
    matched_rows = 0
    matched_sum = 0
    unmatched_sum = 0
    total_sum = 0
    for (raw_month, raw_slug, raw_variant), raw_count in sorted(api_counts.items()):
        count = int(raw_count)
        if count < 0:
            raise ValueError(f"negative request_count for API row {(raw_month, raw_slug, raw_variant)!r}")
        month = _valid_month(str(raw_month)) or str(raw_month).strip()
        slug = str(raw_slug).strip()
        lowered_variant = str(raw_variant).strip().lower()
        primary_variant = lowered_variant or "standard"
        total_sum += count
        target = catalog_key(month, slug, primary_variant)
        if target is None:
            target = fallback_key(month, slug)
        if target is None:
            unmatched_sum += count
            continue
        matched_rows += 1
        matched_sum += count
        matched[target] = matched.get(target, 0) + count

    stats = {
        "requests_rows": len(api_counts),
        "requests_matched": matched_rows,
        "requests_unmatched": len(api_counts) - matched_rows,
        "requests_matched_sum": matched_sum,
        "requests_unmatched_sum": unmatched_sum,
        "requests_total_sum": total_sum,
    }
    return matched, stats


def safe_ratio(numerator: float, denominator: float) -> float | None:
    return numerator / denominator if denominator > 0 else None


def format_number(value: float | int | None, digits: int = 3) -> str:
    if value is None:
        return "n/a"
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_percent(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{format_number(value * 100, 2)} %"


def _export_period_from_name(name: str) -> tuple[str | None, str | None]:
    match = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})", name)
    if match is None:
        return None, None
    return match.group(1), match.group(2)


def build_report(args: argparse.Namespace) -> dict[str, Any]:
    paths: dict[str, Path] = {
        METRIC_PROMPT: args.prompt,
        METRIC_CACHED: args.cached,
        METRIC_COMPLETION: args.completion,
        METRIC_REASONING: args.reasoning,
        METRIC_COST: args.cost,
    }
    if args.total is not None:
        paths[METRIC_TOTAL] = args.total

    metrics: dict[str, dict[tuple[str, str, str], float | int]] = {}
    failures_by_file: dict[str, int] = {}
    for metric in CORE_METRICS + ((METRIC_TOTAL,) if args.total is not None else ()):
        loaded, failures = _load_metric_detailed(paths[metric], metric)
        metrics[metric] = loaded
        failures_by_file[metric] = failures

    union_keys = sorted(set().union(*(set(metrics[metric]) for metric in CORE_METRICS)))
    keys_per_file = {metric: len(metrics[metric]) for metric in paths}
    missing_keys = {metric: len(set(union_keys) - set(metrics[metric])) for metric in paths}
    parse_failures_total = sum(failures_by_file.values())

    negative_uncached_keys = 0
    rows_by_key: dict[tuple[str, str, str], dict[str, float | int]] = {}
    for key in union_keys:
        prompt = int(metrics[METRIC_PROMPT].get(key, 0))
        cached = int(metrics[METRIC_CACHED].get(key, 0))
        completion = int(metrics[METRIC_COMPLETION].get(key, 0))
        reasoning = int(metrics[METRIC_REASONING].get(key, 0))
        cost = float(metrics[METRIC_COST].get(key, 0.0))
        uncached = prompt - cached
        if uncached < 0:
            negative_uncached_keys += 1
            uncached = 0
        rows_by_key[key] = {
            "prompt": prompt,
            "cached": cached,
            "completion": completion,
            "reasoning": reasoning,
            "cost": cost,
            "input_uncached": uncached,
        }

    totals = {
        "prompt": sum(row["prompt"] for row in rows_by_key.values()),
        "cached": sum(row["cached"] for row in rows_by_key.values()),
        "completion": sum(row["completion"] for row in rows_by_key.values()),
        "reasoning": sum(row["reasoning"] for row in rows_by_key.values()),
        "input_uncached": sum(row["input_uncached"] for row in rows_by_key.values()),
        "cost_usd": sum(float(row["cost"]) for row in rows_by_key.values()),
    }
    total_uncached = int(totals["input_uncached"])
    total_cost = float(totals["cost_usd"])
    total_keys = len(union_keys)

    requests_by_key: dict[tuple[str, str, str], int] | None = None
    join_stats: dict[str, int] = {}
    catalog_name: str | None = None
    matched_total_requests = 0
    matched_total_cost = 0.0
    matched_prompt_tokens = 0
    token_coverage: float | None = None
    request_coverage: float | None = None
    requests_arg = getattr(args, "requests_csv", None)
    if requests_arg is not None:
        raw_counts = load_metric(requests_arg, METRIC_REQUESTS)
        api_counts: dict[tuple[str, str, str], int] = {}
        for (raw_month, slug, variant), count_value in raw_counts.items():
            month_key = _valid_month(raw_month) or raw_month
            api_key = (month_key, slug, variant)
            api_counts[api_key] = api_counts.get(api_key, 0) + int(count_value)
        catalog_arg = getattr(args, "catalog", None)
        catalog_path = Path(catalog_arg) if catalog_arg is not None else default_catalog_path()
        catalog_models = load_catalog_models(catalog_path) if catalog_path is not None else []
        if catalog_path is not None:
            catalog_name = Path(catalog_path).name
        joined_requests, join_stats = join_requests(api_counts, union_keys, catalog_models)
        positive_requests = {key: count for key, count in joined_requests.items() if count > 0}
        if not positive_requests:
            raise ValueError(
                "Requests-CSV ohne zugeordnete Explorer-Schluessel mit request_count > 0; "
                "Join/Katalog pruefen statt ein leeres Request-Profil zu schreiben."
            )
        requests_by_key = positive_requests
        matched_total_requests = sum(positive_requests.values())
        matched_total_cost = sum(float(rows_by_key[key]["cost"]) for key in positive_requests)
        matched_prompt_tokens = sum(int(rows_by_key[key]["prompt"]) for key in positive_requests)
        token_coverage = safe_ratio(float(matched_prompt_tokens), float(totals["prompt"]))
        request_coverage = safe_ratio(float(matched_total_requests), float(join_stats["requests_total_sum"]))
    request_mode = requests_by_key is not None
    matched_average_cost = safe_ratio(matched_total_cost, float(matched_total_requests)) if request_mode else None
    _raw_std_without = getattr(args, "std_without", None)
    _raw_std_with = getattr(args, "std_with", None)
    std_without_value = float(_raw_std_without) if _raw_std_without is not None else 13068.891745602165
    std_with_value = float(_raw_std_with) if _raw_std_with is not None else 7120.892116182573

    def cohort_profile(name: str, keys: list[tuple[str, str, str]], std_uncached: float) -> dict[str, Any]:
        cohort = [rows_by_key[key] for key in keys]
        sums = {
            "prompt": sum(int(row["prompt"]) for row in cohort),
            "input_uncached": sum(int(row["input_uncached"]) for row in cohort),
            "cache": sum(int(row["cached"]) for row in cohort),
            "output": sum(int(row["completion"]) for row in cohort),
            "reasoning": sum(int(row["reasoning"]) for row in cohort),
            "cost_usd": sum(float(row["cost"]) for row in cohort),
        }
        cache_per = safe_ratio(float(sums["cache"]), float(sums["input_uncached"]))
        output_per = safe_ratio(float(sums["output"]), float(sums["input_uncached"]))
        if request_mode:
            if requests_by_key is None:
                raise RuntimeError("request_mode requires request counts")
            cohort_requests = sum(int(requests_by_key.get(key, 0)) for key in keys)
            return {
                "name": name,
                "rows": cohort_requests,
                "task_share": safe_ratio(float(cohort_requests), float(matched_total_requests)),
                "sums": sums,
                "cache_per_uncached_input": cache_per,
                "output_per_uncached_input": output_per,
                "average_tokens_per_task": {
                    "input_uncached": safe_ratio(float(sums["input_uncached"]), float(cohort_requests)),
                    "cache": safe_ratio(float(sums["cache"]), float(cohort_requests)),
                    "output": safe_ratio(float(sums["output"]), float(cohort_requests)),
                },
                "actual_cost": {
                    "cost_total_rows": cohort_requests,
                    "cost_total_sum_usd": sums["cost_usd"],
                    "cost_total_average_usd_per_row": safe_ratio(sums["cost_usd"], float(cohort_requests)),
                    "cache_cost_adjustment_sum_usd": None,
                    "cost_share_of_observed_total": safe_ratio(sums["cost_usd"], matched_total_cost),
                },
            }
        avg_cost_per_row = safe_ratio(sums["cost_usd"], len(keys))
        return {
            "name": name,
            "rows": len(keys),
            "task_share": safe_ratio(float(sums["input_uncached"]), float(total_uncached)),
            "sums": sums,
            "cache_per_uncached_input": cache_per,
            "output_per_uncached_input": output_per,
            "average_tokens_per_task": {
                "input_uncached": std_uncached,
                "cache": std_uncached * cache_per if cache_per is not None else None,
                "output": std_uncached * output_per if output_per is not None else None,
            },
            "actual_cost": {
                "cost_total_rows": len(keys),
                "cost_total_sum_usd": sums["cost_usd"],
                "cost_total_average_usd_per_row": avg_cost_per_row,
                "cache_cost_adjustment_sum_usd": None,
                "cost_share_of_observed_total": safe_ratio(sums["cost_usd"], total_cost),
            },
        }

    eligible_keys = (
        [key for key in union_keys if requests_by_key is not None and requests_by_key.get(key, 0) > 0]
        if request_mode
        else union_keys
    )
    without_keys = [key for key in eligible_keys if int(rows_by_key[key]["cached"]) == 0]
    with_keys = [key for key in eligible_keys if int(rows_by_key[key]["cached"]) > 0]
    without_cache = cohort_profile("without_cache", without_keys, std_without_value)
    with_cache = cohort_profile("with_cache", with_keys, std_with_value)
    profiles = {"without_cache": without_cache, "with_cache": with_cache}

    weighted_tokens: dict[str, float | None] = {}
    for field in ("input_uncached", "cache", "output"):
        weighted: float | None = 0.0
        for profile in profiles.values():
            share = profile["task_share"]
            avg = profile["average_tokens_per_task"][field]
            if share is None or avg is None:
                weighted = None
                break
            weighted += share * avg
        weighted_tokens[field] = weighted

    observed_average_per_row = safe_ratio(total_cost, total_keys)
    if request_mode:
        reconstructed_row_share = sum(
            (profile["task_share"] or 0.0) * (profile["actual_cost"]["cost_total_average_usd_per_row"] or 0.0)
            for profile in profiles.values()
        )
        reconstructed_token_share = reconstructed_row_share
    else:
        reconstructed_row_share = sum(
            (profile["rows"] / total_keys if total_keys else 0.0)
            * (profile["actual_cost"]["cost_total_average_usd_per_row"] or 0.0)
            for profile in profiles.values()
        )
        reconstructed_token_share = sum(
            (profile["task_share"] or 0.0) * (profile["actual_cost"]["cost_total_average_usd_per_row"] or 0.0)
            for profile in profiles.values()
        )

    months = sorted({key[0] for key in union_keys})
    models = sorted({key[1] for key in union_keys})
    min_month = months[0] if months else None
    max_month = months[-1] if months else None

    total_consistency: dict[str, Any] | None = None
    if args.total is not None:
        total_sum = sum(int(value) for value in metrics[METRIC_TOTAL].values())
        prompt_plus_completion = int(totals["prompt"]) + int(totals["completion"])
        per_key_differences = {
            key: int(metrics[METRIC_TOTAL][key]) - int(rows_by_key[key]["prompt"]) - int(rows_by_key[key]["completion"])
            for key in union_keys
            if key in metrics[METRIC_TOTAL]
        }
        differing = {key: diff for key, diff in per_key_differences.items() if diff != 0}
        largest_key = max(differing, key=lambda key: abs(differing[key])) if differing else None
        total_consistency = {
            "file": args.total.name,
            "keys_in_total_file": len(metrics[METRIC_TOTAL]),
            "keys_in_union_not_in_total_file": len(set(union_keys) - set(metrics[METRIC_TOTAL])),
            "keys_in_total_file_not_in_union": len(set(metrics[METRIC_TOTAL]) - set(union_keys)),
            "tokens_total_sum": total_sum,
            "prompt_plus_completion_sum": prompt_plus_completion,
            "difference_total_minus_prompt_plus_completion": total_sum - prompt_plus_completion,
            "keys_with_difference_to_prompt_plus_completion": len(differing),
            "largest_difference": (
                {"key": list(largest_key), "difference": differing[largest_key]} if largest_key is not None else None
            ),
            "note": (
                "Die tokens_total-Datei geht nicht in die Rechnung ein (kein --total-Beitrag zu "
                "uncached/cache/output/cost); sie wird nur gegen prompt+completion geprueft."
            ),
        }

    provided_total = float(args.billing_total)
    difference = total_cost - provided_total
    export_start, export_end = _export_period_from_name(args.cost.name)
    if export_start is not None and export_end is not None:
        export_text = f"{export_start} bis {export_end}"
    else:
        export_text = "aus dem Dateinamen nicht ableitbar"
    billing = {
        "observed_cost_field": "total_usage",
        "observed_log_cost_total_usd": total_cost,
        "provided_account_consumption_usd": provided_total,
        "difference_log_minus_account_usd": difference,
        "absolute_difference_usd": abs(difference),
        "tolerance_usd": 1.0,
        "status": (
            "match_within_1usd_of_user_reported_total"
            if abs(difference) <= 1.0
            else "deviates_from_user_reported_total"
        ),
        "log_start_date": min_month,
        "log_end_date": max_month,
        "export_period_start": export_start,
        "export_period_end": export_end,
        "interpretation": (
            f"Der Explorer-Export (`{args.cost.name}`) nennt den Zeitraum {export_text}. "
            "Die Zeilen sind Monats-Buckets (date__month, jeweils Monatserster); "
            f"log_start_date/log_end_date sind daher die Bucket-Anfaenge {min_month} bis {max_month}, "
            "keine tagesgenauen Grenzen. Die beobachtete Log-Summe wird mit dem vom Nutzer "
            "angegebenen Kontenverbrauch verglichen; Toleranz 1 USD."
        ),
    }

    ordered_inputs = [paths[metric].name for metric in CORE_METRICS[:4]]
    if args.total is not None:
        ordered_inputs.append(args.total.name)
    ordered_inputs.append(args.cost.name)

    weighted_cost_profile = {
        "weight_basis": (
            "uncached_token_share (token-share): task_share ist der Anteil der Kohorte an den "
            "uncached Tokens gesamt. Die Explorer-Aggregate enthalten keine Request-Anzahl, "
            "daher ist die Gewichtung ueber Tokenanteile die einzige aus den Aggregaten ableitbare "
            "Gewichtung; sie ist ausdrucklich kein Request-/Aufgabenanteil."
        ),
        "formula": (
            "weighted_cost = uncached_token_share_without_cache * actual_cost_without_cache_per_aggregate_row "
            "+ uncached_token_share_with_cache * actual_cost_with_cache_per_aggregate_row "
            "(Preisformel je Standard-Aufgabe mit denselben Anteilen und den average_tokens_per_task)"
        ),
        "price_formula_template_usd_per_task": (
            "(uncached_input * input_price_usd_per_million + cache * cache_price_usd_per_million "
            "+ output * output_price_usd_per_million) / 1_000_000"
        ),
        "standard_task_uncached_tokens": {
            "without_cache": std_without_value,
            "with_cache": std_with_value,
            "source": STANDARD_TASK_SOURCE,
        },
        "profiles": profiles,
        "weighted_average_tokens_per_task": weighted_tokens,
        "actual_cost_reconciliation": {
            "observed_total_cost_usd": total_cost,
            "observed_average_cost_usd_per_task": observed_average_per_row,
            "observed_average_cost_usd_per_aggregate_row": observed_average_per_row,
            "reconstructed_average_from_two_profiles_usd": reconstructed_row_share,
            "reconstruction_residual_usd": (
                reconstructed_row_share - observed_average_per_row if observed_average_per_row is not None else None
            ),
            "reconstructed_average_token_share_weighted_usd": reconstructed_token_share,
            "reconstruction_residual_token_share_weighted_usd": (
                reconstructed_token_share - observed_average_per_row if observed_average_per_row is not None else None
            ),
            "reconstruction_weighting": (
                "Hauptrekonstruktion mit Zeilenanteilen (Aggregatschluessel je Kohorte / "
                "Gesamtzahl) auf den Mittelwert je Aggregatzeile; der token-share-gewichtete "
                "Wert wird zusaetzlich ausgewiesen."
            ),
            "cache_adjustment_is_not_a_positive_cache_price": True,
            "interpretation": (
                "observed_average_cost_usd_per_task ist die Gesamtkostensumme geteilt durch die "
                "Zahl der Aggregatschluessel (Monat x Modell x Variante) und damit ein Wert je "
                "Aggregatzeile, kein Wert je Request/Aufgabe. Die Rekonstruktion mit "
                "Zeilenanteilen bildet diesen Mittelwert je Aggregatzeile exakt nach "
                "(Residuum in reconstruction_residual_usd). Der zusaetzlich ausgewiesene "
                "token-share-gewichtete Wert weicht davon ab, weil task_share hier der Anteil "
                "an den uncached Tokens und nicht der Anteil an Requests oder Aggregatzeilen "
                "ist. Der Explorer liefert keine Cache-Kostensplitung; "
                "cache_cost_adjustment_sum_usd bleibt null und ist kein positiver Cachepreis."
            ),
        },
        "interpretation": (
            "Zwei-Profile-Gewichtung auf Aggregat-Ebene: Kohorten werden auf "
            "Aggregatschluessel-Ebene (cached == 0 gegenueber cached > 0 je "
            "Monat/Modell/Variante) gebildet, nicht je Request. Die Anteile (task_share) "
            "gewichten die uebernommenen Standard-Aufgabengroessen; ein Request-Anteil laesst "
            "sich aus den Explorer-Aggregaten nicht bilden."
        ),
    }

    if request_mode:
        weighted_cost_profile["weight_basis"] = (
            "request_count (request share): task_share ist der Anteil der Kohorte an den zugeordneten "
            "OpenRouter-Requests aus der Analytics-API (Join Monat x Modell x Variante ueber den "
            "OpenRouter-Katalog, Fallback Normalisierung). Nur Explorer-Schluessel mit zugeordneten "
            "Requests (request_count > 0) gehen in die Kohorten ein."
        )
        weighted_cost_profile["formula"] = (
            "weighted_cost = request_share_without_cache * actual_cost_without_cache_per_request "
            "+ request_share_with_cache * actual_cost_with_cache_per_request "
            "(Preisformel je Aufgabe mit denselben Request-Anteilen und den average_tokens_per_task)"
        )
        weighted_cost_profile["standard_task_uncached_tokens"] = {
            "without_cache": without_cache["average_tokens_per_task"]["input_uncached"],
            "with_cache": with_cache["average_tokens_per_task"]["input_uncached"],
            "source": "derived from joined explorer requests",
        }
        reconciliation = weighted_cost_profile["actual_cost_reconciliation"]
        reconciliation["observed_average_cost_usd_per_task"] = matched_average_cost
        reconciliation["matched_total_cost_usd"] = matched_total_cost
        reconciliation["matched_total_requests"] = matched_total_requests
        reconciliation["request_coverage"] = request_coverage
        reconciliation["token_coverage"] = token_coverage
        reconciliation["reconstruction_residual_usd"] = (
            reconstructed_row_share - matched_average_cost if matched_average_cost is not None else None
        )
        reconciliation["reconstruction_residual_token_share_weighted_usd"] = (
            reconstructed_token_share - matched_average_cost if matched_average_cost is not None else None
        )
        reconciliation["reconstruction_weighting"] = (
            "Hauptrekonstruktion mit Request-Anteilen (Kohorten-Requests / zugeordnete Requests gesamt) "
            "auf die mittleren Kosten je Request der gematchten Schluessel; der token-share-gewichtete "
            "Wert ist hier identisch, weil task_share der Request-Anteil ist."
        )
        reconciliation["interpretation"] = (
            "observed_total_cost_usd bleibt die Gesamtkostensumme aller Explorer-Aggregatschluessel. "
            "observed_average_cost_usd_per_task ist im Request-Modus die Summe der Kosten der gematchten "
            "Schluessel geteilt durch die zugeordneten Requests (matched_total_cost_usd / "
            "matched_total_requests) und damit ein echter Wert je Request; die Rekonstruktion mit "
            "Request-Anteilen bildet ihn exakt nach. Der Explorer liefert keine Cache-Kostensplitung; "
            "cache_cost_adjustment_sum_usd bleibt null und ist kein positiver Cachepreis."
        )
        weighted_cost_profile["interpretation"] = (
            "Zwei-Profile-Gewichtung mit echten Request-Zahlen: Kohorten werden auf "
            "Aggregatschluessel-Ebene (cached == 0 gegenueber cached > 0 je Monat/Modell/Variante) "
            "gebildet, aber nur ueber Schluessel mit zugeordneten Requests. rows/task_share sind "
            "Request-Zahlen bzw. Request-Anteile; average_tokens_per_task sind die tatsaechlichen "
            "Durchschnitte je Request der gematchten Aggregate."
        )

    data_quality: dict[str, Any] = {
        "keys_per_file": keys_per_file,
        "missing_keys": missing_keys,
        "parse_failures": parse_failures_total,
        "parse_failures_by_file": failures_by_file,
        "negative_uncached_keys": negative_uncached_keys,
        "months": len(months),
        "month_values": months,
        "models": len(models),
        "model_values": models,
    }
    if request_mode:
        if requests_by_key is None:
            raise RuntimeError("request_mode requires request counts")
        data_quality.update(
            {
                "requests_rows": join_stats["requests_rows"],
                "requests_matched": join_stats["requests_matched"],
                "requests_unmatched": join_stats["requests_unmatched"],
                "requests_matched_sum": join_stats["requests_matched_sum"],
                "requests_unmatched_sum": join_stats["requests_unmatched_sum"],
                "requests_total_sum": join_stats["requests_total_sum"],
                "explorer_keys_without_requests": total_keys - len(requests_by_key),
                "token_coverage": token_coverage,
                "token_coverage_basis": "prompt tokens of matched keys / prompt tokens of all explorer keys",
                "request_coverage": request_coverage,
                "requests_catalog": catalog_name,
                "requests_variant_mapping": REQUESTS_VARIANT_MAPPING,
            }
        )

    return {
        "analysis_version": "explorer-requests-1" if request_mode else "explorer-aggregate-1",
        "grain": "explorer_requests" if request_mode else "explorer_aggregate",
        "input": args.cost.name,
        "inputs": ordered_inputs,
        "generated_at": datetime.now().astimezone().isoformat(),
        "row_count": total_keys,
        "date_range": {"min": min_month, "max": max_month},
        "totals": totals,
        "data_quality": data_quality,
        "total_file_consistency": total_consistency,
        "weighted_cost_profile": weighted_cost_profile,
        "billing_reconciliation": billing,
        "interpretation": {
            "basis": (
                "Outer Join der fuenf Metriken (prompt, cached, completion, reasoning, cost) "
                "auf (Monat, Modell, Variante) mit 0 fuer fehlende Werte; Duplikate werden "
                "aufsummiert, Fusszeilen mit ungueltigem Monat oder leerem Modell entfallen."
            ),
            "uncached_definition": "uncached = prompt - cached je Schluessel, bei negativem Wert auf 0 geklemmt.",
            "cohort_definition": (
                "without_cache: cached == 0; with_cache: cached > 0. Einstufung auf "
                "Aggregat-Schluessel-Ebene (Monat x Modell x Variante), nicht je Request."
                + (
                    " Im Request-Modus zaehlen nur Schluessel mit zugeordneten Requests (request_count > 0)."
                    if request_mode
                    else ""
                )
            ),
            "task_share_deviation": (
                "task_share ist der echte Anteil an den zugeordneten Requests aus der Analytics-API "
                "(request_coverage in data_quality beachten)."
                if request_mode
                else (
                    "task_share ist der Anteil an den uncached Tokens gesamt, NICHT der "
                    "Request-Anteil; die Explorer-Aggregate enthalten keine Request-Anzahl."
                )
            ),
            "standard_task_size": (
                "derived from joined explorer requests: tatsaechliche Durchschnitte je Request der gematchten Aggregate."
                if request_mode
                else STANDARD_TASK_SOURCE + "."
            ),
            "cache_cost": (
                "Der Explorer enthaelt keine Cache-Kostensplitung; "
                "cache_cost_adjustment_sum_usd ist null (kein positiver Cachepreis)."
            ),
            "total_file": (
                total_consistency["note"] if total_consistency is not None else "Keine --total-Datei bereitgestellt."
            ),
            "method_limits": (
                [
                    "Join-Coverage < 100 %: unvermatchte API-Requests und Explorer-Schluessel ohne Requests fehlen in den Kohorten (siehe data_quality).",
                    "Kohorten-Einstufung (cached == 0 gegen cached > 0) bleibt auf Aggregatebene, nicht je Request.",
                    "Variantenzuordnung: " + REQUESTS_VARIANT_MAPPING,
                    "Keine Cache-Kostenaufspaltung im Explorer.",
                ]
                if request_mode
                else [
                    "Keine Request-Anzahl in den Explorer-Aggregaten; Standard-Aufgabengroessen uebernommen.",
                    "Token-gewichtete Anteile statt Request-Anteile (Abweichung im Namen task_share).",
                    "Kohorten auf Aggregatebene statt je Request.",
                    "Keine Cache-Kostenaufspaltung im Explorer.",
                ]
            ),
        },
    }


def markdown(report: dict[str, Any]) -> str:
    totals = report["totals"]
    billing = report["billing_reconciliation"]
    weighted = report["weighted_cost_profile"]
    without_cache = weighted["profiles"]["without_cache"]
    with_cache = weighted["profiles"]["with_cache"]
    quality = report["data_quality"]
    is_requests = report.get("grain") == "explorer_requests"
    reconciliation = weighted.get("actual_cost_reconciliation", {})
    cohort_unit = "Requests" if is_requests else "Aggregatschluessel"
    share_label = "Request-Anteil (task_share)" if is_requests else "Uncached-Anteil (task_share)"
    lines = [
        "# OpenRouter-Tokenprofil aus den Explorer-Aggregaten",
        "",
        f"Kostenquelle: `{report['input']}`  ",
        f"Erstellt: `{report['generated_at']}`  ",
        f"Monats-Buckets: `{report['date_range']['min']}` bis `{report['date_range']['max']}`  ",
        f"Aggregatschluessel ({report['grain']}): **{report['row_count']}**, Monate: **{quality['months']}**, "
        f"Modelle: **{quality['models']}**",
        "",
        "Quellen (nur Dateinamen): " + ", ".join(f"`{name}`" for name in report["inputs"]),
        "",
        "## Gesamtsummen",
        "",
        f"- Prompt gesamt: **{format_number(totals['prompt'], 0)}**",
        f"- Cached gesamt: **{format_number(totals['cached'], 0)}**",
        f"- Completion (Output) gesamt: **{format_number(totals['completion'], 0)}**",
        f"- Reasoning gesamt: **{format_number(totals['reasoning'], 0)}**",
        f"- Uncached gesamt: **{format_number(totals['input_uncached'], 0)}**",
        f"- Kosten gesamt: **${format_number(totals['cost_usd'], 6)}**",
        "",
        "## Kohorten",
        "",
        f"| Profil | {cohort_unit} | Uncached | Cache | Output | Kosten (USD) | "
        f"Cache / Uncached | Output / Uncached | {share_label} | Kostenanteil |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, profile in (("Ohne Cache", without_cache), ("Mit Cache", with_cache)):
        lines.append(
            f"| {label} | {profile['rows']} | {format_number(profile['sums']['input_uncached'], 0)} | "
            f"{format_number(profile['sums']['cache'], 0)} | {format_number(profile['sums']['output'], 0)} | "
            f"{format_number(profile['sums']['cost_usd'], 6)} | "
            f"{format_number(profile['cache_per_uncached_input'], 4)} | "
            f"{format_number(profile['output_per_uncached_input'], 4)} | "
            f"{format_percent(profile['task_share'])} | "
            f"{format_percent(profile['actual_cost']['cost_share_of_observed_total'])} |"
        )
    if is_requests:
        lines.extend(
            [
                "",
                "## Methode (request-gewichtet)",
                "",
                "- Request-Zahlen: OpenRouter-Analytics-API (`request_count` je Monat/Modell/Variante, Granularitaet Monat).",
                f"- Join auf Explorer-Schluessel ueber den OpenRouter-Katalog (Anzeigename; ohne Katalog Fallback per Normalisierung): "
                f"**{quality.get('requests_matched')}** von **{quality.get('requests_rows')}** API-Zeilen zugeordnet "
                f"(**{quality.get('requests_matched_sum')}** Requests).",
                f"- Coverage: Requests **{format_percent(quality.get('request_coverage'))}**, "
                f"Explorer-Prompt-Tokens **{format_percent(quality.get('token_coverage'))}** "
                f"(Basis prompt tokens der gematchten Schluessel); Explorer-Schluessel ohne Requests: "
                f"**{quality.get('explorer_keys_without_requests')}**.",
                f"- Katalogquelle: `{quality.get('requests_catalog')}`. Variantenzuordnung: {quality.get('requests_variant_mapping')}",
                "- Durchschnittliche Tokens je Request sind die tatsaechlichen Kohortenmittel der gematchten Aggregate (keine uebernommenen Standard-Aufgabengroessen).",
            ]
        )
    lines.extend(
        [
            "",
            f"Gesamt: Cache/Uncached **{format_number(safe_ratio(totals['cached'], totals['input_uncached']), 4)}**, "
            f"Output/Uncached **{format_number(safe_ratio(totals['completion'], totals['input_uncached']), 4)}**.",
            "",
            (
                "`task_share` ist der echte Request-Anteil der zugeordneten Analytics-Requests "
                f"(Coverage: {format_percent(quality.get('request_coverage'))}); "
                f"zugeordnete Requests gesamt: **{reconciliation.get('matched_total_requests')}**."
                if is_requests
                else "Achtung: `task_share` ist der Anteil an den uncached Tokens gesamt, **nicht** der "
                "Request-Anteil. Die Explorer-Aggregate enthalten keine Request-Anzahl."
            ),
            "",
            "## Durchschnittliche Tokens je Request" if is_requests else "## Standard-Aufgabengroessen",
            "",
            (
                "Die durchschnittlichen Tokens je Aufgabe sind die tatsaechlichen Mittel je Request der "
                "gematchten Explorer-Aggregate (Kohorten-Token-Summen / Kohorten-Requests), "
                "`derived from joined explorer requests`."
                if is_requests
                else "Die Explorer-Aggregate enthalten keine Request-Anzahl. Die uncached Tokens je "
                "Standard-Aufgabe werden deshalb aus "
                "`analysis/openrouter_token_profile_since_20260602_20261013.json` "
                "(`weighted_cost_profile.profiles.*.average_tokens_per_task.input_uncached`) "
                "uebernommen; Cache und Output folgen den Kohortenverhaeltnissen."
            ),
            "",
            "| Profil | Uncached je Aufgabe | Cache je Aufgabe | Output je Aufgabe | "
            + ("Ist-Kosten je Request (USD) |" if is_requests else "Ist-Kosten je Aggregatzeile (USD) |"),
            "|---|---:|---:|---:|---:|",
            f"| Ohne Cache | {format_number(without_cache['average_tokens_per_task']['input_uncached'], 1)} | "
            f"{format_number(without_cache['average_tokens_per_task']['cache'], 1)} | "
            f"{format_number(without_cache['average_tokens_per_task']['output'], 1)} | "
            f"{format_number(without_cache['actual_cost']['cost_total_average_usd_per_row'], 6)} |",
            f"| Mit Cache | {format_number(with_cache['average_tokens_per_task']['input_uncached'], 1)} | "
            f"{format_number(with_cache['average_tokens_per_task']['cache'], 1)} | "
            f"{format_number(with_cache['average_tokens_per_task']['output'], 1)} | "
            f"{format_number(with_cache['actual_cost']['cost_total_average_usd_per_row'], 6)} |",
            "",
            f"Gewichtete durchschnittliche Tokens je Standard-Aufgabe: "
            f"Uncached **{format_number(weighted['weighted_average_tokens_per_task']['input_uncached'], 1)}**, "
            f"Cache **{format_number(weighted['weighted_average_tokens_per_task']['cache'], 1)}**, "
            f"Output **{format_number(weighted['weighted_average_tokens_per_task']['output'], 1)}** "
            "(anteilsgewichtet mit task_share).",
            "",
            "## Abgleich mit dem angegebenen Kontenverbrauch",
            "",
            f"- Kosten aus dem Explorer-Log: **${format_number(billing['observed_log_cost_total_usd'], 6)}**",
            f"- Angegebener Kontenverbrauch (--billing-total): "
            f"**${format_number(billing['provided_account_consumption_usd'], 2)}**",
            f"- Differenz Log minus Konto: **${format_number(billing['difference_log_minus_account_usd'], 6)}**",
            f"- Status (Toleranz 1 USD): **`{billing['status']}`**",
            f"- Monats-Buckets: **{billing['log_start_date']} bis {billing['log_end_date']}**",
            f"- {billing['interpretation']}",
            "",
            "## Datenqualitaet",
            "",
            f"- Schluessel je Datei: `{json.dumps(quality['keys_per_file'], ensure_ascii=False, sort_keys=True)}`",
            f"- Fehlende Schluessel je Datei (gegenueber dem Union-Join): "
            f"`{json.dumps(quality['missing_keys'], ensure_ascii=False, sort_keys=True)}`",
            f"- Parse-Fehler (Metrikwerte, als 0 gezaehlt): **{quality['parse_failures']}**",
            f"- Schluessel mit negativem uncached (auf 0 geklemmt): **{quality['negative_uncached_keys']}**",
            f"- Monate: **{quality['months']}**, Modelle: **{quality['models']}**",
        ]
    )
    if is_requests:
        lines.extend(
            [
                f"- Requests-API-Zeilen: **{quality.get('requests_rows')}**, zugeordnet: **{quality.get('requests_matched')}**, "
                f"unmatched: **{quality.get('requests_unmatched')}**",
                f"- Requests zugeordnet/unzugeordnet/gesamt: **{quality.get('requests_matched_sum')}** / "
                f"**{quality.get('requests_unmatched_sum')}** / **{quality.get('requests_total_sum')}**",
                f"- Explorer-Schluessel ohne Requests: **{quality.get('explorer_keys_without_requests')}**; "
                f"Token-Coverage (Prompt): **{format_percent(quality.get('token_coverage'))}**; "
                f"Request-Coverage: **{format_percent(quality.get('request_coverage'))}**",
                f"- Gematchte Kosten: **${format_number(reconciliation.get('matched_total_cost_usd'), 6)}** "
                f"von **${format_number(totals['cost_usd'], 6)}** (alle Explorer-Schluessel)",
            ]
        )
    consistency = report.get("total_file_consistency")
    if consistency is not None:
        lines.extend(
            [
                "",
                "## Konsistenznotiz zur tokens_total-Datei",
                "",
                f"`{consistency['file']}`: Summe **{format_number(consistency['tokens_total_sum'], 0)}**, "
                f"Prompt+Completion **{format_number(consistency['prompt_plus_completion_sum'], 0)}**, "
                f"Differenz **{format_number(consistency['difference_total_minus_prompt_plus_completion'], 0)}**. "
                "Die Datei geht nicht in die Rechnung ein.",
            ]
        )
        largest = consistency.get("largest_difference")
        if largest is not None:
            key_month, key_model, key_variant = largest["key"]
            lines.append(
                f"Die Differenz betrifft **{consistency['keys_with_difference_to_prompt_plus_completion']}** "
                f"Schluessel; die groesste Einzelabweichung ist `{key_month}`, `{key_model}`, `{key_variant}` "
                f"mit **{format_number(largest['difference'], 0)}**."
            )
    lines.extend(
        [
            "",
            "## Methodengrenzen",
            "",
            *(
                [
                    "- Join-Coverage unter 100 % laesst unvermatchte API-Requests/Explorer-Schluessel in den Kohorten aus (siehe Datenqualitaet).",
                    "- `task_share` ist der Request-Anteil der zugeordneten Requests.",
                    "- Kohorten auf Aggregatebene (Monat x Modell x Variante): `cached == 0` gegen `cached > 0`, nicht je Request.",
                    "- Keine Cache-Kostenaufspaltung im Explorer; das Cache-Adjustment bleibt null und ist kein positiver Cachepreis.",
                ]
                if is_requests
                else [
                    "- Keine Request-Anzahl in den Explorer-Aggregaten; die Standard-Aufgabengroessen werden uebernommen.",
                    "- `task_share` ist token-gewichtet (Anteil an den uncached Tokens), kein Request-Anteil.",
                    "- Kohorten auf Aggregatebene (Monat x Modell x Variante): `cached == 0` gegen `cached > 0`, nicht je Request.",
                    "- Keine Cache-Kostenaufspaltung im Explorer; das Cache-Adjustment bleibt null und ist kein positiver Cachepreis.",
                ]
            ),
            "- Monats-Buckets beginnen jeweils am Monatsersten; der Exportzeitraum steht im Dateinamen der Kosten-CSV.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    args = parse_args()
    if getattr(args, "fetch_requests", False):
        fetched_rows = fetch_request_counts(args.start, args.end)
        save_requests_csv(fetched_rows, args.requests_out)
        print(
            json.dumps(
                {
                    "requests_rows": len(fetched_rows),
                    "requests_total": sum(int(row["request_count"]) for row in fetched_rows),
                    "requests_out": args.requests_out.name,
                    "start": args.start,
                    "end": args.end,
                },
                ensure_ascii=False,
            )
        )
        if args.json is None or args.markdown is None:
            return
        args.requests_csv = args.requests_out
    report = build_report(args)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    args.markdown.write_text(markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "rows": report["row_count"],
                "cost_total_usd": report["totals"]["cost_usd"],
                "uncached_total": report["totals"]["input_uncached"],
                "json": args.json.name,
                "markdown": args.markdown.name,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
