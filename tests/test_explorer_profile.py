"""Tests for analysis/openrouter_explorer_profile.py (real tmp files, no mocks)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))

from openrouter_explorer_profile import (
    build_report,
    fetch_request_counts,
    join_requests,
    load_metric,
    markdown,
    parse_analytics_rows,
    parse_cost_parts,
    parse_token_value,
    resolve_management_key,
    save_requests_csv,
)


def test_parse_cost_parts_joins_csv_split_fields() -> None:
    assert parse_cost_parts(["'0", "003618'"]) == pytest.approx(0.003618)
    assert parse_cost_parts(["'4,855811'"]) == pytest.approx(4.855811)


def test_parse_cost_parts_whole_amount_and_thousand_dots() -> None:
    assert parse_cost_parts(["'116", "178049'"]) == pytest.approx(116.178049)
    assert parse_cost_parts(["'116,178049'"]) == pytest.approx(116.178049)
    assert parse_cost_parts(["1.234,56"]) == pytest.approx(1234.56)


def test_parse_token_value_plain_and_thousand_dots() -> None:
    assert parse_token_value("38441") == 38441
    assert parse_token_value("1.081.271") == 1081271
    assert parse_token_value("3.030") == 3030


def test_load_metric_skips_header_footer_and_sums_duplicates(tmp_path: Path) -> None:
    path = tmp_path / "mini_prompt.csv"
    path.write_text(
        "date__month,model,variant,tokens_prompt\n"
        "2026-07-01,Model A,standard,100\n"
        "2026-07-01,Model A,standard,1.200\n"
        "2026-08-01,,standard,5\n"
        ",Summe,,999999\n",
        encoding="utf-8",
    )
    assert load_metric(path, "prompt") == {("2026-07-01", "Model A", "standard"): 1300}


def test_load_metric_parses_one_cost_row_with_decimal_comma(tmp_path: Path) -> None:
    path = tmp_path / "mini_cost.csv"
    path.write_text(
        "date__month,model,variant,total_usage\n2026-07-01,Model A,standard,'0,003618'\n",
        encoding="utf-8",
    )
    result = load_metric(path, "cost")
    assert list(result) == [("2026-07-01", "Model A", "standard")]
    assert result[("2026-07-01", "Model A", "standard")] == pytest.approx(0.003618)


ANALYTICS_FIXTURE = {
    "data": {
        "cachedAt": 1767225600000,
        "data": [
            {
                "date__month": "2026-11-01",
                "model": "deepseek/deepseek-v4.1-flash-20261017",
                "variant": "standard",
                "request_count": 123,
            },
            {
                "date__month": "2026-12-01",
                "model": "meta/muse-ember-1.1-20261208",
                "variant": "free",
                "request_count": 45,
            },
        ],
        "metadata": {"query_time_ms": 12, "row_count": 2, "truncated": False},
    }
}


def test_parse_analytics_rows_unwraps_data_data_and_metadata() -> None:
    rows = parse_analytics_rows(ANALYTICS_FIXTURE)
    assert rows == ANALYTICS_FIXTURE["data"]["data"]


def test_parse_analytics_rows_rejects_truncated_response() -> None:
    payload = {"data": {"data": [], "metadata": {"truncated": True, "row_count": 1000}}}
    with pytest.raises(ValueError, match="truncated"):
        parse_analytics_rows(payload)


def test_parse_analytics_rows_skips_empty_model_zero_count_row() -> None:
    import copy

    payload = copy.deepcopy(ANALYTICS_FIXTURE)
    payload["data"]["data"].append(
        {"date__month": "2026-10-01", "model": "", "variant": "standard", "request_count": 0}
    )
    assert parse_analytics_rows(payload) == ANALYTICS_FIXTURE["data"]["data"]

    payload["data"]["data"][-1]["request_count"] = 5
    with pytest.raises(ValueError, match="empty month or model"):
        parse_analytics_rows(payload)


def test_resolve_management_key_prefers_process_env_then_machine() -> None:
    def reader() -> str:
        return "machine-dummy-key"  # injected registry reader, no real key

    assert (
        resolve_management_key({"OPENROUTER_MANAGEMENT_KEY": " env-dummy-key "}, machine_reader=reader)
        == "env-dummy-key"
    )
    assert resolve_management_key({}, machine_reader=reader, user_reader=lambda: None) == "machine-dummy-key"
    with pytest.raises(RuntimeError, match="Machine"):
        resolve_management_key({}, machine_reader=lambda: None, user_reader=lambda: None)


def test_resolve_management_key_env_beats_user_beats_machine() -> None:
    user_reader = lambda: "user-dummy-key"  # noqa: E731 - injected registry reader, no real key
    machine_reader = lambda: "machine-dummy-key"  # noqa: E731
    assert (
        resolve_management_key(
            {"OPENROUTER_MANAGEMENT_KEY": "env-dummy-key"},
            machine_reader=machine_reader,
            user_reader=user_reader,
        )
        == "env-dummy-key"
    )
    assert resolve_management_key({}, machine_reader=machine_reader, user_reader=user_reader) == "user-dummy-key"
    assert resolve_management_key({}, machine_reader=machine_reader, user_reader=lambda: None) == "machine-dummy-key"


def test_fetch_request_counts_posts_time_range_and_parses(monkeypatch: pytest.MonkeyPatch) -> None:
    import io
    import json
    import urllib.request

    captured: dict[str, object] = {}

    class _Response(io.BytesIO):
        def __enter__(self) -> "_Response":
            return self

        def __exit__(self, *exc: object) -> bool:
            return False

    def fake_urlopen(request: object, timeout: float | None = None) -> _Response:
        captured["data"] = json.loads(request.data.decode("utf-8"))  # type: ignore[attr-defined]
        captured["url"] = request.full_url  # type: ignore[attr-defined]
        return _Response(json.dumps(ANALYTICS_FIXTURE).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    rows = fetch_request_counts("2026-06-30T00:00:00Z", "2026-12-10T23:59:59Z", api_key="dummy-key-not-real")
    assert rows == ANALYTICS_FIXTURE["data"]["data"]
    assert captured["url"] == "https://openrouter.ai/api/v1/analytics/query"
    body = captured["data"]
    assert isinstance(body, dict)
    assert body["metrics"] == ["request_count"]
    assert body["dimensions"] == ["model", "variant"]
    assert body["time_range"] == {"start": "2026-06-30T00:00:00Z", "end": "2026-12-10T23:59:59Z"}
    assert "timeRange" not in body
    assert body["limit"] == 1000


def test_fetch_request_counts_reports_http_status_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    import urllib.error
    import urllib.request

    def fake_urlopen(request: object, timeout: float | None = None) -> None:
        raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, None)  # type: ignore[attr-defined]

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(RuntimeError, match="403") as excinfo:
        fetch_request_counts("2026-06-30T00:00:00Z", "2026-12-10T23:59:59Z", api_key="dummy-key-not-real")
    assert "dummy-key-not-real" not in str(excinfo.value)


def test_save_requests_csv_roundtrip_through_metric_loader(tmp_path: Path) -> None:
    path = tmp_path / "requests.csv"
    rows = [
        {
            "date__month": "2026-11-01",
            "model": "deepseek/deepseek-v4.1-flash-20261017",
            "variant": "standard",
            "request_count": 123,
        },
        {"date__month": "2026-11", "model": "meta/muse-ember-1.1-20261208", "variant": "free", "request_count": 45},
    ]
    save_requests_csv(rows, path)
    assert path.read_text(encoding="utf-8").splitlines()[0] == "date__month,model,variant,request_count"
    assert load_metric(path, "request_count") == {
        ("2026-11-01", "deepseek/deepseek-v4.1-flash-20261017", "standard"): 123,
        ("2026-11-01", "meta/muse-ember-1.1-20261208", "free"): 45,
    }


CATALOG_FIXTURE = [
    {
        "id": "deepseek/deepseek-v4.1-flash-1017",
        "canonical_slug": "deepseek/deepseek-v4.1-flash-20261017",
        "name": "DeepSeek: DeepSeek V4.1 Flash 1017",
    },
    {
        "id": "meta/muse-ember-1.1:free",
        "canonical_slug": "meta/muse-ember-1.1-20261208",
        "name": "Meta: Muse Ember 1.1 (free)",
    },
]


def test_join_requests_catalog_dated_slug_free_and_legacy_fallback() -> None:
    explorer_keys = {
        ("2026-11-01", "DeepSeek V4.1 Flash 1017", "standard"),
        ("2026-12-01", "Muse Ember 1.1", "free"),
        ("2026-07-01", "Legacy Model 0101", "standard"),
        ("2026-08-01", "Legacy Model 0101", "standard"),
        ("2026-08-01", "Legacy-Model 0101", "standard"),
    }
    api_rows = {
        ("2026-11-01", "deepseek/deepseek-v4.1-flash-20261017", "standard"): 100,
        ("2026-12-01", "meta/muse-ember-1.1-20261208", "free"): 50,
        ("2026-07-01", "legacy/legacy-model-20260101", "standard"): 7,
        ("2026-08-01", "legacy/legacy-model-20260101", "standard"): 9,
        ("2026-09-01", "nobody/unknown-model-20260901", "standard"): 3,
    }
    matched, stats = join_requests(api_rows, explorer_keys, CATALOG_FIXTURE)
    assert matched == {
        ("2026-11-01", "DeepSeek V4.1 Flash 1017", "standard"): 100,
        ("2026-12-01", "Muse Ember 1.1", "free"): 50,
        ("2026-07-01", "Legacy Model 0101", "standard"): 7,
    }
    assert stats["requests_rows"] == 5
    assert stats["requests_matched"] == 3
    assert stats["requests_unmatched"] == 2
    assert stats["requests_matched_sum"] == 157
    assert stats["requests_total_sum"] == 169


def _write_metric_csv(path: Path, header: str, rows: list[str]) -> Path:
    path.write_text(header + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return path


def test_build_report_request_weighted_mini_calculation(tmp_path: Path) -> None:
    import argparse

    prompt = _write_metric_csv(
        tmp_path / "prompt.csv",
        "date__month,model,variant,tokens_prompt",
        [
            "2026-07-01,Model A,standard,1000",
            "2026-07-01,Model B,standard,3000",
            "2026-08-01,Model C,standard,9000",
        ],
    )
    cached = _write_metric_csv(
        tmp_path / "cached.csv",
        "date__month,model,variant,cached_tokens",
        [
            "2026-07-01,Model A,standard,0",
            "2026-07-01,Model B,standard,1000",
            "2026-08-01,Model C,standard,0",
        ],
    )
    completion = _write_metric_csv(
        tmp_path / "completion.csv",
        "date__month,model,variant,tokens_completion",
        [
            "2026-07-01,Model A,standard,200",
            "2026-07-01,Model B,standard,600",
            "2026-08-01,Model C,standard,900",
        ],
    )
    reasoning = _write_metric_csv(
        tmp_path / "reasoning.csv",
        "date__month,model,variant,reasoning_tokens",
        [
            "2026-07-01,Model A,standard,0",
            "2026-07-01,Model B,standard,0",
            "2026-08-01,Model C,standard,0",
        ],
    )
    cost = _write_metric_csv(
        tmp_path / "cost.csv",
        "date__month,model,variant,total_usage",
        [
            "2026-07-01,Model A,standard,1.0",
            "2026-07-01,Model B,standard,3.0",
            "2026-08-01,Model C,standard,9.0",
        ],
    )
    requests_csv = _write_metric_csv(
        tmp_path / "requests.csv",
        "date__month,model,variant,request_count",
        [
            "2026-07-01,acme/model-a-20260701,standard,10",
            "2026-07-01,acme/model-b-20260701,standard,30",
            "2026-07-01,acme/model-x-20260701,standard,7",
        ],
    )
    catalog = tmp_path / "catalog.json"
    catalog.write_text(
        '{"data": ['
        '{"id": "acme/model-a", "canonical_slug": "acme/model-a-20260701", "name": "Acme: Model A"}, '
        '{"id": "acme/model-b", "canonical_slug": "acme/model-b-20260701", "name": "Acme: Model B"}'
        "]}",
        encoding="utf-8",
    )
    args = argparse.Namespace(
        prompt=prompt,
        cached=cached,
        completion=completion,
        reasoning=reasoning,
        cost=cost,
        total=None,
        billing_total=116.0,
        std_without=999.0,
        std_with=888.0,
        requests_csv=requests_csv,
        catalog=catalog,
        fetch_requests=False,
        start="2026-06-30T00:00:00Z",
        end="2026-12-10T23:59:59Z",
        requests_out=None,
    )
    report = build_report(args)

    assert report["grain"] == "explorer_requests"
    profiles = report["weighted_cost_profile"]["profiles"]
    without = profiles["without_cache"]
    with_cache = profiles["with_cache"]
    assert without["rows"] == 10
    assert without["task_share"] == pytest.approx(0.25)
    assert without["average_tokens_per_task"] == {"input_uncached": 100.0, "cache": 0.0, "output": 20.0}
    assert without["actual_cost"]["cost_total_rows"] == 10
    assert without["actual_cost"]["cost_total_sum_usd"] == pytest.approx(1.0)
    assert without["actual_cost"]["cost_total_average_usd_per_row"] == pytest.approx(0.1)
    assert without["actual_cost"]["cost_share_of_observed_total"] == pytest.approx(0.25)

    assert with_cache["rows"] == 30
    assert with_cache["task_share"] == pytest.approx(0.75)
    assert with_cache["average_tokens_per_task"]["input_uncached"] == pytest.approx(2000 / 30)
    assert with_cache["average_tokens_per_task"]["cache"] == pytest.approx(1000 / 30)
    assert with_cache["average_tokens_per_task"]["output"] == pytest.approx(20.0)
    assert with_cache["actual_cost"]["cost_share_of_observed_total"] == pytest.approx(0.75)

    weighted = report["weighted_cost_profile"]
    assert weighted["weighted_average_tokens_per_task"]["input_uncached"] == pytest.approx(75.0)
    assert weighted["weighted_average_tokens_per_task"]["cache"] == pytest.approx(25.0)
    assert weighted["weighted_average_tokens_per_task"]["output"] == pytest.approx(20.0)
    assert weighted["standard_task_uncached_tokens"]["source"] == "derived from joined explorer requests"
    assert weighted["standard_task_uncached_tokens"]["without_cache"] == pytest.approx(100.0)
    assert weighted["standard_task_uncached_tokens"]["with_cache"] == pytest.approx(2000 / 30)

    reconciliation = weighted["actual_cost_reconciliation"]
    assert reconciliation["observed_total_cost_usd"] == pytest.approx(13.0)
    assert reconciliation["matched_total_cost_usd"] == pytest.approx(4.0)
    assert reconciliation["observed_average_cost_usd_per_task"] == pytest.approx(0.1)
    # Billing bleibt gegen die Gesamtkosten aller Explorer-Schlüssel gerechnet.
    assert report["billing_reconciliation"]["observed_log_cost_total_usd"] == pytest.approx(13.0)

    quality = report["data_quality"]
    assert quality["requests_rows"] == 3
    assert quality["requests_matched"] == 2
    assert quality["requests_unmatched"] == 1
    assert quality["explorer_keys_without_requests"] == 1
    assert quality["token_coverage"] == pytest.approx(4000 / 13000)
    assert quality["request_coverage"] == pytest.approx(40 / 47)

    text = markdown(report)
    assert "Analytics-API" in text
    assert "40" in text
    assert "Request-Anteil" in text
