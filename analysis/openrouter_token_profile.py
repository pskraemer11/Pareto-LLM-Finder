from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any, cast

TOKEN_FIELDS = ("tokens_prompt", "tokens_cached", "tokens_completion", "tokens_reasoning")
COST_FIELDS = ("cost_total", "cost_cache", "cost_web_search", "cost_file_processing", "byok_usage_inference")
PRIMARY_FINISH_REASONS = {"complete", "stop", "tool_calls"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Derive a reproducible token-volume profile from an OpenRouter activity CSV."
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--json", required=True, type=Path)
    parser.add_argument("--markdown", required=True, type=Path)
    parser.add_argument(
        "--billing-total",
        type=float,
        default=None,
        help="Optionaler, extern belegter Kontenverbrauch in USD für den vollständigen Logzeitraum.",
    )
    parser.add_argument("--billing-period-start", type=date.fromisoformat, default=None)
    parser.add_argument("--billing-period-end", type=date.fromisoformat, default=None)
    return parser.parse_args()


def parse_int(value: str | None) -> int | None:
    if value is None or value.strip() == "":
        return None
    try:
        parsed = int(float(value))
    except ValueError:
        return None
    return parsed if parsed >= 0 else None


def parse_bool(value: str | None) -> bool | None:
    if value is None or value.strip() == "":
        return None
    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    return None


def parse_float(value: str | None) -> float | None:
    if value is None or value.strip() == "":
        return None
    try:
        parsed = float(value)
    except ValueError:
        return None
    return parsed if math.isfinite(parsed) else None


def quantile(values: list[float], probability: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def safe_ratio(numerator: float, denominator: float) -> float | None:
    return numerator / denominator if denominator > 0 else None


def format_number(value: float | int | None, digits: int = 3) -> str:
    if value is None:
        return "n/a"
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def read_rows(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    malformed = 0
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        for raw in reader:
            parsed = {field: raw.get(field) for field in fieldnames}
            for field in TOKEN_FIELDS:
                parsed[field] = parse_int(raw.get(field))
            for field in COST_FIELDS:
                parsed[field] = parse_float(raw.get(field))
            parsed["cancelled"] = parse_bool(raw.get("cancelled"))
            parsed["finish_reason_normalized"] = (raw.get("finish_reason_normalized") or "<missing>").strip().lower()
            parsed["created_at"] = (raw.get("created_at") or "").strip()
            parsed["day"] = parsed["created_at"][:10] if len(parsed["created_at"]) >= 10 else "<missing-day>"
            parsed["model_permaslug"] = (raw.get("model_permaslug") or "").strip() or "<missing-model>"
            parsed["provider_name"] = (raw.get("provider_name") or "").strip() or "<missing-provider>"
            if not parsed["created_at"] or not parsed["model_permaslug"]:
                malformed += 1
            rows.append(parsed)
    return rows, {"fieldnames": fieldnames, "malformed_identity_or_time_rows": malformed}


def row_metrics(row: dict[str, Any]) -> dict[str, Any] | None:
    prompt = row["tokens_prompt"]
    cached = row["tokens_cached"]
    completion = row["tokens_completion"]
    reasoning = row["tokens_reasoning"]
    if prompt is None or cached is None or completion is None:
        return None
    if cached > prompt:
        return {"invalid_cache_gt_prompt": True}
    uncached = prompt - cached
    return {
        "prompt_total": prompt,
        "cache": cached,
        "input_uncached": uncached,
        "output": completion,
        "reasoning": reasoning,
        "cache_share_of_prompt": safe_ratio(cached, prompt),
        "cache_to_uncached_input": safe_ratio(cached, uncached),
        "output_to_uncached_input": safe_ratio(completion, uncached),
        "output_to_prompt": safe_ratio(completion, prompt),
        "actual_cost_total": row.get("cost_total"),
        "cache_cost_adjustment": row.get("cost_cache") or 0.0,
    }


def aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    metric_rows: list[dict[str, Any]] = []
    invalid_cache_gt_prompt = 0
    for row in rows:
        metrics = row_metrics(row)
        if metrics is None:
            continue
        if metrics.get("invalid_cache_gt_prompt"):
            invalid_cache_gt_prompt += 1
            continue
        metric_rows.append({"row": row, "metrics": metrics})

    sums = {"input_uncached": 0, "cache": 0, "output": 0, "reasoning": 0, "prompt_total": 0}
    for item in metric_rows:
        for field in sums:
            sums[field] += item["metrics"][field] or 0

    ratio_fields = ("cache_share_of_prompt", "cache_to_uncached_input", "output_to_uncached_input", "output_to_prompt")
    ratios = {
        field: {
            "n": sum(item["metrics"][field] is not None for item in metric_rows),
            "median": quantile(
                [item["metrics"][field] for item in metric_rows if item["metrics"][field] is not None], 0.5
            ),
            "p25": quantile(
                [item["metrics"][field] for item in metric_rows if item["metrics"][field] is not None], 0.25
            ),
            "p75": quantile(
                [item["metrics"][field] for item in metric_rows if item["metrics"][field] is not None], 0.75
            ),
        }
        for field in ratio_fields
    }
    return {
        "rows_with_complete_token_fields": len(metric_rows),
        "invalid_cache_gt_prompt": invalid_cache_gt_prompt,
        "sums": sums,
        "volume_relation_uncached_input_cache_output": {
            "uncached_input": sums["input_uncached"],
            "cache": sums["cache"],
            "output": sums["output"],
            "cache_per_uncached_input": safe_ratio(sums["cache"], sums["input_uncached"]),
            "output_per_uncached_input": safe_ratio(sums["output"], sums["input_uncached"]),
            "uncached_input_share_of_three_way_volume": safe_ratio(
                sums["input_uncached"], sums["input_uncached"] + sums["cache"] + sums["output"]
            ),
            "cache_share_of_three_way_volume": safe_ratio(
                sums["cache"], sums["input_uncached"] + sums["cache"] + sums["output"]
            ),
            "output_share_of_three_way_volume": safe_ratio(
                sums["output"], sums["input_uncached"] + sums["cache"] + sums["output"]
            ),
        },
        "row_level_ratio_distribution": ratios,
        "actual_cost": actual_cost_summary(metric_rows),
    }


def actual_cost_summary(metric_rows: list[dict[str, Any]]) -> dict[str, Any]:
    observed = [
        item["metrics"]["actual_cost_total"] for item in metric_rows if item["metrics"]["actual_cost_total"] is not None
    ]
    cache_adjustments = [item["metrics"]["cache_cost_adjustment"] for item in metric_rows]
    total = sum(observed)
    cache_adjustment = sum(cache_adjustments)
    cache_tokens = sum(item["metrics"]["cache"] for item in metric_rows)
    return {
        "cost_total_rows": len(observed),
        "cost_total_sum_usd": total,
        "cost_total_average_usd_per_row": safe_ratio(total, len(observed)),
        "cache_cost_adjustment_sum_usd": cache_adjustment,
        "cache_cost_adjustment_average_usd_per_row": safe_ratio(cache_adjustment, len(metric_rows)),
        "cache_cost_adjustment_per_million_cached_tokens_usd": safe_ratio(cache_adjustment * 1_000_000, cache_tokens),
        "cost_before_cache_adjustment_sum_usd": total - cache_adjustment,
    }


def group_summary(rows: list[dict[str, Any]], key: str, limit: int = 30) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get(key) or "<missing>")].append(row)
    summaries: list[dict[str, Any]] = []
    for group, group_rows in grouped.items():
        profile = aggregate(group_rows)
        sums = profile["sums"]
        summaries.append(
            {
                "group": group,
                "rows": len(group_rows),
                "finish_reasons": dict(Counter(row["finish_reason_normalized"] for row in group_rows)),
                "provider_names": dict(Counter(row["provider_name"] for row in group_rows)),
                "sums": sums,
                "cache_per_uncached_input": profile["volume_relation_uncached_input_cache_output"][
                    "cache_per_uncached_input"
                ],
                "output_per_uncached_input": profile["volume_relation_uncached_input_cache_output"][
                    "output_per_uncached_input"
                ],
                "median_cache_share_of_prompt": profile["row_level_ratio_distribution"]["cache_share_of_prompt"][
                    "median"
                ],
                "median_output_to_uncached_input": profile["row_level_ratio_distribution"]["output_to_uncached_input"][
                    "median"
                ],
            }
        )
    summaries.sort(
        key=lambda item: item["sums"]["input_uncached"] + item["sums"]["cache"] + item["sums"]["output"], reverse=True
    )
    return summaries[:limit]


def weighted_cost_profile(rows: list[dict[str, Any]]) -> dict[str, Any]:
    no_cache_rows = [row for row in rows if (row.get("tokens_cached") or 0) == 0]
    cache_active_rows = [row for row in rows if (row.get("tokens_cached") or 0) > 0]

    def profile(name: str, cohort_rows: list[dict[str, Any]]) -> dict[str, Any]:
        aggregate_profile = aggregate(cohort_rows)
        count = len(cohort_rows)
        sums = aggregate_profile["sums"]
        return {
            "name": name,
            "rows": count,
            "task_share": safe_ratio(count, len(rows)),
            "average_tokens_per_task": {
                field: safe_ratio(sums[field], count) for field in ("input_uncached", "cache", "output")
            },
            "cache_per_uncached_input": aggregate_profile["volume_relation_uncached_input_cache_output"][
                "cache_per_uncached_input"
            ],
            "output_per_uncached_input": aggregate_profile["volume_relation_uncached_input_cache_output"][
                "output_per_uncached_input"
            ],
            "actual_cost": aggregate_profile["actual_cost"],
        }

    no_cache = profile("without_cache", no_cache_rows)
    cache_active = profile("with_cache", cache_active_rows)
    total_actual_cost = sum((row.get("cost_total") or 0.0) for row in rows)
    for profile_data in (no_cache, cache_active):
        profile_data["actual_cost"]["cost_share_of_observed_total"] = safe_ratio(
            profile_data["actual_cost"]["cost_total_sum_usd"], total_actual_cost
        )
    weighted_average_cost = safe_ratio(total_actual_cost, len(rows))
    weighted_tokens = {
        field: safe_ratio(
            sum(
                (row.get("tokens_prompt") or 0) - (row.get("tokens_cached") or 0)
                if field == "input_uncached"
                else (row.get("tokens_cached") or 0)
                if field == "cache"
                else (row.get("tokens_completion") or 0)
                for row in rows
            ),
            len(rows),
        )
        for field in ("input_uncached", "cache", "output")
    }
    reconstructed_total = sum(
        profile_data["task_share"] * profile_data["actual_cost"]["cost_total_average_usd_per_row"]
        for profile_data in (no_cache, cache_active)
    )
    return {
        "weight_basis": "request_count",
        "formula": "weighted_cost = share_without_cache * actual_cost_without_cache_per_task + share_with_cache * actual_cost_with_cache_per_task",
        "price_formula_template_usd_per_task": "(uncached_input * input_price_usd_per_million + cache * cache_price_usd_per_million + output * output_price_usd_per_million) / 1_000_000",
        "profiles": {"without_cache": no_cache, "with_cache": cache_active},
        "weighted_average_tokens_per_task": weighted_tokens,
        "actual_cost_reconciliation": {
            "observed_cost_field": "cost_total",
            "signed_cache_adjustment_field": "cost_cache",
            "observed_total_cost_usd": total_actual_cost,
            "observed_average_cost_usd_per_task": weighted_average_cost,
            "reconstructed_average_from_two_profiles_usd": reconstructed_total,
            "reconstruction_residual_usd": reconstructed_total - weighted_average_cost
            if reconstructed_total is not None and weighted_average_cost is not None
            else None,
            "cache_adjustment_is_not_a_positive_cache_price": True,
        },
        "interpretation": "The two-profile weighting exactly reconstructs the observed mean cost when weighted by request count. It validates the cohort weighting, not a universal three-component price table. Exact price-based prediction still requires a historical, exact model/provider price snapshot for the log period.",
    }


def build_report(
    path: Path,
    metadata: dict[str, Any],
    rows: list[dict[str, Any]],
    primary_rows: list[dict[str, Any]],
    valid_rows: list[dict[str, Any]],
    all_profile: dict[str, Any],
    primary_profile: dict[str, Any],
    billing_total_usd: float | None,
    billing_period_start: date | None,
    billing_period_end: date | None,
) -> dict[str, Any]:
    timestamps = []
    for row in rows:
        try:
            timestamps.append(datetime.fromisoformat(row["created_at"]))
        except ValueError:
            continue
    valid_token_rows = [
        row for row in rows if (metrics := row_metrics(row)) is not None and not metrics.get("invalid_cache_gt_prompt")
    ]
    cache_active_rows = [row for row in primary_rows if (row.get("tokens_cached") or 0) > 0]
    cost_total_values = [row.get("cost_total") for row in rows]
    cost_cache_values: list[float] = [
        cast(float, row.get("cost_cache")) for row in rows if row.get("cost_cache") is not None
    ]
    return {
        "analysis_version": "1.2",
        "input": str(path),
        "generated_at": datetime.now().astimezone().isoformat(),
        "schema": metadata,
        "row_count": len(rows),
        "date_range": {
            "min": min(timestamps).isoformat(sep=" ") if timestamps else None,
            "max": max(timestamps).isoformat(sep=" ") if timestamps else None,
        },
        "data_quality": {
            "missing_required_token_rows": len(rows) - len(valid_token_rows),
            "cancelled_rows": sum(row["cancelled"] is True for row in rows),
            "finish_reason_counts": dict(Counter(row["finish_reason_normalized"] for row in rows)),
            "models": len({row["model_permaslug"] for row in rows}),
            "providers": len({row["provider_name"] for row in rows}),
            "active_days": len({row["day"] for row in rows if row["day"] != "<missing-day>"}),
            "reasoning_nonzero_rows": sum((row.get("tokens_reasoning") or 0) > 0 for row in rows),
            "reasoning_gt_completion_rows": sum(
                (row.get("tokens_reasoning") or 0) > (row.get("tokens_completion") or 0) for row in rows
            ),
            "completion_token_sum": sum((row.get("tokens_completion") or 0) for row in rows),
            "reasoning_token_sum": sum((row.get("tokens_reasoning") or 0) for row in rows),
            "cost_total_missing_rows": sum(value is None for value in cost_total_values),
            "cost_total_negative_rows": sum((value or 0) < 0 for value in cost_total_values),
            "cost_cache_nonzero_rows": sum(value not in (None, 0.0) for value in cost_cache_values),
            "cost_cache_negative_rows": sum(value < 0 for value in cost_cache_values),
            "cost_cache_positive_rows": sum(value > 0 for value in cost_cache_values),
        },
        "cohorts": {
            "all_rows_with_valid_tokens": {
                "definition": "Required token fields present, non-negative, and tokens_cached <= tokens_prompt.",
                "profile": all_profile,
            },
            "primary_rows": {
                "definition": "Not cancelled, valid token fields, finish_reason_normalized in complete|stop|tool_calls; length-truncated and other finishes are excluded from the primary relation.",
                "profile": primary_profile,
            },
            "cache_active_primary_rows": {
                "definition": "Primary rows with tokens_cached > 0; characterizes cache-bearing traffic separately from the typical uncached row.",
                "profile": aggregate(cache_active_rows),
            },
            "excluded_from_primary": len(rows) - len(primary_rows),
        },
        "weighted_cost_profile": weighted_cost_profile(primary_rows),
        "billing_reconciliation": billing_reconciliation(
            weighted_cost_profile(valid_rows),
            billing_total_usd,
            min(timestamps).date() if timestamps else None,
            max(timestamps).date() if timestamps else None,
            billing_period_start,
            billing_period_end,
        ),
        "by_model": group_summary(primary_rows, "model_permaslug"),
        "by_variant": group_summary(primary_rows, "variant"),
        "by_day": group_summary(primary_rows, "day", limit=60),
        "interpretation": {
            "input_definition": "tokens_prompt is treated as reported prompt volume; derived uncached input is tokens_prompt - tokens_cached.",
            "cache_definition": "tokens_cached is retained as a separate volume and is not added to tokens_prompt a second time.",
            "output_definition": "tokens_completion is treated as reported completion volume. tokens_reasoning is reported separately and is not added again to avoid double counting if it is a completion subcomponent.",
            "reasoning_quality_note": "OpenRouter documentation describes reasoning tokens as included within completion tokens, but this export contains rows where tokens_reasoning > tokens_completion. The two columns are therefore not added; the anomaly is reported for source reconciliation.",
            "cost_formula_warning": "A token-volume relation is not itself a price coefficient. Use cost = uncached_input * input_price + cache * cache_price + output * output_price; document any empirical task-profile multiplier separately. Validate the weighted result against the observed cost_total field when available.",
        },
    }


def billing_reconciliation(
    log_profile: dict[str, Any],
    billing_total_usd: float | None,
    log_start_date: date | None,
    log_end_date: date | None,
    billing_period_start: date | None,
    billing_period_end: date | None,
) -> dict[str, Any]:
    observed = log_profile["actual_cost_reconciliation"]["observed_total_cost_usd"]
    difference = observed - billing_total_usd if billing_total_usd is not None else None
    tolerance = 0.01
    start_covered = billing_period_start is None or (
        log_start_date is not None and log_start_date <= billing_period_start
    )
    end_covered = billing_period_end is None or (log_end_date is not None and log_end_date >= billing_period_end)
    coverage_complete = start_covered and end_covered
    within_tolerance = difference is not None and abs(difference) <= tolerance
    return {
        "scope": "all rows with complete valid token fields, including rows excluded from the primary relation",
        "observed_cost_field": "cost_total",
        "observed_log_cost_total_usd": observed,
        "provided_account_consumption_usd": billing_total_usd,
        "difference_log_minus_account_usd": difference,
        "absolute_difference_usd": abs(difference) if difference is not None else None,
        "comparison_tolerance_usd": tolerance,
        "log_start_date": log_start_date.isoformat() if log_start_date else None,
        "log_end_date": log_end_date.isoformat() if log_end_date else None,
        "billing_period_start": billing_period_start.isoformat() if billing_period_start else None,
        "billing_period_end": billing_period_end.isoformat() if billing_period_end else None,
        "coverage_start_covered": start_covered,
        "coverage_end_covered": end_covered,
        "coverage_complete": coverage_complete,
        "status": (
            "not_run"
            if billing_total_usd is None
            else "mismatch"
            if not within_tolerance
            else "match_within_cent_tolerance"
            if coverage_complete
            else "match_within_cent_tolerance_but_log_coverage_incomplete"
        ),
        "interpretation": "The full valid-token log is used for billing reconciliation because length-truncated or otherwise non-primary requests can still incur cost. The account value is a user-provided period total, not an API snapshot.",
    }


def markdown(report: dict[str, Any]) -> str:
    all_relation = report["cohorts"]["all_rows_with_valid_tokens"]["profile"][
        "volume_relation_uncached_input_cache_output"
    ]
    primary_relation = report["cohorts"]["primary_rows"]["profile"]["volume_relation_uncached_input_cache_output"]
    active_relation = report["cohorts"]["cache_active_primary_rows"]["profile"][
        "volume_relation_uncached_input_cache_output"
    ]
    weighted = report["weighted_cost_profile"]
    no_cache_cost = weighted["profiles"]["without_cache"]
    cache_active_cost = weighted["profiles"]["with_cache"]
    actual_cost = weighted["actual_cost_reconciliation"]
    billing = report["billing_reconciliation"]
    data_quality = report["data_quality"]
    lines = [
        "# OpenRouter-Tokenprofil",
        "",
        f"Quelle: `{report['input']}`  ",
        f"Erstellt: `{report['generated_at']}`  ",
        f"Zeitraum: `{report['date_range']['min']}` bis `{report['date_range']['max']}`  ",
        f"Zeilen: **{report['row_count']}**, Modelle: **{data_quality['models']}**, Provider: **{data_quality['providers']}**, aktive Tage: **{data_quality['active_days']}**",
        "",
        "## Abgrenzung",
        "",
        "Die Primärrelation verwendet nur nicht abgebrochene Zeilen mit vollständigen, nichtnegativen Tokenfeldern und den Abschlussgründen `complete`, `stop` oder `tool_calls`. `length`-Zeilen werden für die robuste Hauptrelation ausgeschlossen, aber in der Datenqualitätsübersicht behalten.",
        "",
        "`tokens_prompt` wird als gemeldetes Promptvolumen behandelt. Das abgeleitete nicht gecachte Inputvolumen ist `tokens_prompt - tokens_cached`. `tokens_cached` wird separat geführt und nicht ein zweites Mal zum Prompt addiert. `tokens_completion` wird als gemeldetes Outputvolumen verwendet; `tokens_reasoning` wird separat berichtet und nicht erneut addiert. Die OpenRouter-Dokumentation beschreibt Reasoning-Tokens als Bestandteil der Completion-Tokens; im vorliegenden Export gibt es jedoch Zeilen mit mehr Reasoning- als Completion-Tokens. Daher wird die Spalte nicht addiert, sondern als Datenqualitätsindikator ausgewiesen: https://openrouter.ai/docs/api/api-reference/generations/get-generation",
        "",
        "## Datenqualität",
        "",
        f"- Abgebrochene Zeilen: **{data_quality['cancelled_rows']}**",
        f"- Zeilen ohne vollständige verwertbare Tokenfelder: **{data_quality['missing_required_token_rows']}**",
        f"- Aus der Primärrelation ausgeschlossen: **{report['cohorts']['excluded_from_primary']}**",
        f"- Abschlussgründe: `{json.dumps(data_quality['finish_reason_counts'], ensure_ascii=False)}`",
        f"- Zeilen mit Reasoning-Tokens: **{data_quality['reasoning_nonzero_rows']}**; Zeilen mit `tokens_reasoning > tokens_completion`: **{data_quality['reasoning_gt_completion_rows']}**",
        "",
        "## Aggregierte Tokenrelation",
        "",
        "| Kohorte | Uncached Input | Cache | Output | Cache / Input | Output / Input | Input-Anteil | Cache-Anteil | Output-Anteil |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        f"| Alle gültigen Tokenzeilen | {format_number(report['cohorts']['all_rows_with_valid_tokens']['profile']['sums']['input_uncached'], 0)} | {format_number(report['cohorts']['all_rows_with_valid_tokens']['profile']['sums']['cache'], 0)} | {format_number(report['cohorts']['all_rows_with_valid_tokens']['profile']['sums']['output'], 0)} | {format_number(all_relation['cache_per_uncached_input'])} | {format_number(all_relation['output_per_uncached_input'])} | {format_number(all_relation['uncached_input_share_of_three_way_volume'] * 100, 2)} % | {format_number(all_relation['cache_share_of_three_way_volume'] * 100, 2)} % | {format_number(all_relation['output_share_of_three_way_volume'] * 100, 2)} % |",
        f"| Primärkohorte | {format_number(report['cohorts']['primary_rows']['profile']['sums']['input_uncached'], 0)} | {format_number(report['cohorts']['primary_rows']['profile']['sums']['cache'], 0)} | {format_number(report['cohorts']['primary_rows']['profile']['sums']['output'], 0)} | {format_number(primary_relation['cache_per_uncached_input'])} | {format_number(primary_relation['output_per_uncached_input'])} | {format_number(primary_relation['uncached_input_share_of_three_way_volume'] * 100, 2)} % | {format_number(primary_relation['cache_share_of_three_way_volume'] * 100, 2)} % | {format_number(primary_relation['output_share_of_three_way_volume'] * 100, 2)} % |",
        "",
        "## Robuste Zeilenverteilungen der Primärkohorte",
        "",
        "| Verhältnis | Median | P25 | P75 |",
        "|---|---:|---:|---:|",
    ]
    for field, label in (
        ("cache_share_of_prompt", "Cache-Anteil am Prompt"),
        ("cache_to_uncached_input", "Cache / Uncached Input"),
        ("output_to_uncached_input", "Output / Uncached Input"),
        ("output_to_prompt", "Output / Prompt"),
    ):
        values = report["cohorts"]["primary_rows"]["profile"]["row_level_ratio_distribution"][field]
        lines.append(
            f"| {label} | {format_number(values['median'])} | {format_number(values['p25'])} | {format_number(values['p75'])} |"
        )
    lines.extend(
        [
            "",
            "## Cache-aktive Primärkohorte",
            "",
            f"Von **{report['cohorts']['primary_rows']['profile']['rows_with_complete_token_fields']}** Primärzeilen haben **{report['cohorts']['cache_active_primary_rows']['profile']['rows_with_complete_token_fields']}** mindestens einen Cache-Token. In dieser Teilmenge beträgt das aggregierte Verhältnis Cache/Uncached-Input **{format_number(active_relation['cache_per_uncached_input'])}** und Output/Uncached-Input **{format_number(active_relation['output_per_uncached_input'])}**.",
            "",
            "## Kostenabgleich mit OpenRouter",
            "",
            "Die beiden Profile werden nach Aufgabenzeilen gewichtet, nicht nach dem Median einzelner Tokenverhältnisse. Das ist eine separate Reconciliation gegen den im Export enthaltenen Ist-Kostenwert `cost_total`.",
            "",
            "| Profil | Zeilen | Aufgabenanteil | Kostenanteil | Input je Aufgabe | Cache je Aufgabe | Output je Aufgabe | Ist-Kosten je Aufgabe | signiertes Cache-Adjustment |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
            f"| Ohne Cache | {no_cache_cost['rows']} | {format_number(no_cache_cost['task_share'] * 100, 2)} % | {format_number(no_cache_cost['actual_cost']['cost_share_of_observed_total'] * 100, 2)} % | {format_number(no_cache_cost['average_tokens_per_task']['input_uncached'], 1)} | {format_number(no_cache_cost['average_tokens_per_task']['cache'], 1)} | {format_number(no_cache_cost['average_tokens_per_task']['output'], 1)} | ${format_number(no_cache_cost['actual_cost']['cost_total_average_usd_per_row'], 6)} | ${format_number(no_cache_cost['actual_cost']['cache_cost_adjustment_sum_usd'], 6)} gesamt |",
            f"| Mit Cache | {cache_active_cost['rows']} | {format_number(cache_active_cost['task_share'] * 100, 2)} % | {format_number(cache_active_cost['actual_cost']['cost_share_of_observed_total'] * 100, 2)} % | {format_number(cache_active_cost['average_tokens_per_task']['input_uncached'], 1)} | {format_number(cache_active_cost['average_tokens_per_task']['cache'], 1)} | {format_number(cache_active_cost['average_tokens_per_task']['output'], 1)} | ${format_number(cache_active_cost['actual_cost']['cost_total_average_usd_per_row'], 6)} | ${format_number(cache_active_cost['actual_cost']['cache_cost_adjustment_sum_usd'], 6)} gesamt |",
            "",
            f"Gewichtete Ist-Kosten je Aufgabe: **${format_number(actual_cost['observed_average_cost_usd_per_task'], 6)}**. Die Rekonstruktion aus den beiden Profilen ergibt **${format_number(actual_cost['reconstructed_average_from_two_profiles_usd'], 6)}**; Residuum: **${format_number(actual_cost['reconstruction_residual_usd'], 12)}**.",
            f"Ist-Kosten Primärkohorte gesamt: **${format_number(actual_cost['observed_total_cost_usd'], 6)}**. `cost_cache` wird als signiertes Kosten-Adjustment behandelt, nicht als positiver Cachepreis; das aggregierte Adjustment beträgt **${format_number(weighted['profiles']['without_cache']['actual_cost']['cache_cost_adjustment_sum_usd'] + weighted['profiles']['with_cache']['actual_cost']['cache_cost_adjustment_sum_usd'], 6)}**.",
            "",
            "## Abgleich mit dem Kontenverbrauch",
            "",
            "Für die Abrechnung wird die vollständige gültige Tokenmenge verwendet, also einschließlich technisch abgeschlossener oder `length`-begrenzter Zeilen, die aus der Primärrelation ausgeschlossen sind, aber Kosten verursachen können.",
            "",
            f"- `cost_total` aus dem vollständigen Log: **${format_number(billing['observed_log_cost_total_usd'], 6)}**",
            f"- Extern angegebener Kontenverbrauch: **${format_number(billing['provided_account_consumption_usd'], 2)}**",
            f"- Differenz Log minus Konto: **${format_number(billing['difference_log_minus_account_usd'], 6)}**",
            f"- Ergebnis bei Toleranz von 0,01 USD: **`{billing['status']}`**",
            f"- Logabdeckung: **{billing['log_start_date']} bis {billing['log_end_date']}**; Referenzzeitraum: **{billing['billing_period_start']} bis {billing['billing_period_end']}**; vollständig abgedeckt: **{billing['coverage_complete']}**",
            "",
            "## Interpretation für die Kostenformel",
            "",
            "Die Logdaten liefern zwei empirische Aufgabenprofile. Für eine konkrete Modell-/Providerpreiszeile wird jeweils gerechnet:",
            "",
            "`Kosten je Aufgabe = (UncachedInput x Inputpreis + Cache x Cachepreis + Output x Outputpreis) / 1.000.000`",
            "",
            "Für das Workbook müssen Input-, Cache- und Outputpreise des exakten Modells/Providers aus einem zeitlich passenden OpenRouter-Preissnapshot stammen. Der vorliegende Export validiert die Gewichtung gegen `cost_total`; er ersetzt keinen historischen Preis-Snapshot. Ein aktueller Katalog ohne exakte Modell-/Provider-ID darf nicht per Fuzzy-Match verwendet werden.",
            "",
            "## Top-Modelle nach Primärvolumen",
            "",
            "| Modell | Zeilen | Uncached Input | Cache | Output | Cache/Input | Output/Input |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in report["by_model"][:15]:
        lines.append(
            f"| `{item['group']}` | {item['rows']} | {format_number(item['sums']['input_uncached'], 0)} | {format_number(item['sums']['cache'], 0)} | {format_number(item['sums']['output'], 0)} | {format_number(item['cache_per_uncached_input'])} | {format_number(item['output_per_uncached_input'])} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    args = parse_args()
    rows, metadata = read_rows(args.input)
    valid_rows = [
        row for row in rows if (metrics := row_metrics(row)) is not None and not metrics.get("invalid_cache_gt_prompt")
    ]
    primary_rows = [
        row
        for row in valid_rows
        if row["cancelled"] is not True and row["finish_reason_normalized"] in PRIMARY_FINISH_REASONS
    ]
    report = build_report(
        args.input,
        metadata,
        rows,
        primary_rows,
        valid_rows,
        aggregate(valid_rows),
        aggregate(primary_rows),
        args.billing_total,
        args.billing_period_start,
        args.billing_period_end,
    )
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    args.markdown.write_text(markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "rows": report["row_count"],
                "primary_rows": len(primary_rows),
                "json": str(args.json),
                "markdown": str(args.markdown),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
