"""Pure-helper tests for automation/refresh_workbook.py (no IO, no network)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))

from refresh_workbook import (
    OR_MODELS_URL,
    _default_source_workbook,
    _find_latest_snapshot,
    _next_free_path,
    _resolve_report_input,
    best_free_candidate,
    build_aa_or_matches,
    compatible_effort,
    currency_number_format,
    identity_label,
    is_free_price,
    is_long_context,
    is_numeric_cell_value,
    model_effort,
    model_identity_key,
    normalize,
    or_identity,
    pareto_frontier,
    price_values,
    provider_key,
    rebuild_aa_intelligence_cost_chart,
    resolve_paths,
    short_context_models,
    weighted_formula,
)


def test_normalize_strips_non_alphanumeric_and_lowercases() -> None:
    assert normalize("GPT-4.1 (20260101)") == "gpt4120260101"
    assert normalize(None) == ""
    assert normalize("  Qwen3-Coder_30B ") == "qwen3coder30b"


def test_model_effort_detects_aliases_and_defaults_to_unspecified() -> None:
    assert model_effort("model-thinking") == "reasoning"
    assert model_effort("model med") == "medium"
    assert model_effort("model minimal") == "min"
    assert model_effort("model max") == "max"
    assert model_effort("model") == "unspecified"


def test_model_identity_key_drops_generic_tokens() -> None:
    assert model_identity_key("DeepSeek V4.1 Flash Free") == "deepseekv41flash"
    assert model_identity_key("gpt-5.2-chat-latest") == "gpt52"


def test_provider_key_maps_aliases() -> None:
    assert provider_key("AliBaba Cloud") == "qwen"
    assert provider_key("mistralai") == "mistral"
    assert provider_key("SomeVendor") == "somevendor"


def test_compatible_effort_allows_unspecified_on_either_side() -> None:
    assert compatible_effort("unspecified", "high")
    assert compatible_effort("high", "unspecified")
    assert compatible_effort("high", "high")
    assert not compatible_effort("high", "low")


def test_is_free_price_requires_both_prices_to_be_exactly_zero() -> None:
    assert is_free_price(0.0, 0.0)
    assert is_free_price(0, 0.0)
    assert not is_free_price(0.0, 0.01)
    assert not is_free_price(0.01, 0.0)
    assert not is_free_price(None, 0.0)
    assert not is_free_price(0.0, None)
    assert not is_free_price(True, 0.0)


def test_pareto_frontier_of_paid_group_is_unaffected_by_free_models() -> None:
    paid = [
        (0.015, 51.0, "Terra", 37),
        (0.031, 57.0, "Sol", 17),
        (0.05, 45.0, "Dominated", 99),
    ]
    free = [
        (0.0, 41.0, "Free Best", 62),
        (0.0, 12.0, "Free Worst", 63),
    ]
    frontier = pareto_frontier(paid)
    assert [item[2] for item in frontier] == ["Terra", "Sol"]
    # The free winner must not join the paid frontier and must be the free
    # model with the highest intelligence only.
    free_winner = best_free_candidate(free)
    assert free_winner is not None
    assert free_winner[2] == "Free Best"
    assert free_winner[1] == 41.0


def test_best_free_candidate_is_deterministic_and_handles_empty_groups() -> None:
    assert best_free_candidate([]) is None
    ties = [
        (0.0, 50.0, "First", 5),
        (0.0, 50.0, "Second", 6),
    ]
    winner = best_free_candidate(ties)
    assert winner is not None
    assert winner[2] == "First"


def test_is_long_context_detects_markers() -> None:
    assert is_long_context({"id": "model:long", "canonical_slug": "", "name": ""})
    assert is_long_context({"id": "model-extended-context", "canonical_slug": "", "name": ""})
    assert not is_long_context({"id": "model", "canonical_slug": "", "name": ""})


def test_identity_label() -> None:
    assert identity_label("deepseekv41", "high") == "deepseekv41@high"
    assert identity_label("", "high") == "unresolved"


def test_price_values_converts_per_token_to_per_million() -> None:
    model = {
        "pricing": {
            "prompt": "0.000001",
            "completion": "0.000002",
            "input_cache_read": "0.0000005",
            "input_cache_write": "-1",
        }
    }
    assert price_values(model) == (1.0, 2.0, 0.5, None)


def test_price_values_free_model_gets_zero_cache_prices() -> None:
    model = {"pricing": {"prompt": "0", "completion": "0"}}
    assert price_values(model) == (0.0, 0.0, 0.0, 0.0)


def test_price_values_paid_model_keeps_missing_cache_unverified() -> None:
    model = {"pricing": {"prompt": "0.000001", "completion": "0.000002"}}
    assert price_values(model) == (1.0, 2.0, None, None)


def test_weighted_formula_references_profile_and_row() -> None:
    formula = weighted_formula(5, "B")
    assert formula.startswith("=IF(COUNTA(B5:E5)>0,")
    assert "Kostenprofil OpenRouter" in formula
    assert formula.endswith('"")')


def test_currency_number_format_precision_branches() -> None:
    assert "0.000000" in currency_number_format(0.0001)
    assert "0.000;" in currency_number_format(0.01)
    assert currency_number_format(1.5).endswith("0.00")
    assert is_numeric_cell_value(1)
    assert not is_numeric_cell_value(True)


def test_build_parser_defaults_without_touching_the_filesystem() -> None:
    from refresh_workbook import build_parser

    args = build_parser().parse_args(["--dry-run", "--offline"])
    assert args.dry_run is True
    assert args.offline is True
    assert args.workbook is None
    assert args.root == Path(__file__).resolve().parents[1]


def test_default_source_workbook_picks_newest_dated_copy(tmp_path: Path) -> None:
    workbook_dir = tmp_path / "workbook"
    workbook_dir.mkdir()
    (workbook_dir / "Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013.xlsx").touch()
    newest = workbook_dir / "Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v28.xlsx"
    newest.touch()
    (workbook_dir / "Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v24.before_chart.xlsx").touch()
    assert _default_source_workbook(tmp_path) == newest


def test_default_source_workbook_excludes_the_run_date(tmp_path: Path) -> None:
    workbook_dir = tmp_path / "workbook"
    workbook_dir.mkdir()
    (workbook_dir / "Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v28.xlsx").touch()
    today = workbook_dir / "Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261210_v2.xlsx"
    today.touch()
    assert _default_source_workbook(tmp_path, "20261210").name.endswith("20261015_v28.xlsx")


def test_default_source_workbook_falls_back_when_no_dated_copy(tmp_path: Path) -> None:
    (tmp_path / "workbook").mkdir()
    assert _default_source_workbook(tmp_path).name == "Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx"


def test_find_latest_snapshot_searches_subdirectories(tmp_path: Path) -> None:
    nested = tmp_path / "OpenRouter"
    nested.mkdir()
    snapshot = nested / "openrouter-models-snapshot-20261013.json"
    snapshot.write_text("{}", encoding="utf-8")
    assert _find_latest_snapshot(tmp_path, ("openrouter-models-snapshot-*.json",)) == snapshot


def test_resolve_report_input_finds_nested_legacy_path(tmp_path: Path) -> None:
    nested = tmp_path / "OpenRouter"
    nested.mkdir()
    log = nested / "openrouter_activity.csv"
    log.write_text("a,b\n", encoding="utf-8")
    assert _resolve_report_input(tmp_path, "openrouter_activity.csv") == log
    with pytest.raises(FileNotFoundError):
        _resolve_report_input(tmp_path, "fehlt.csv")


def test_resolve_paths_uses_dated_source_and_refuses_overwrite(tmp_path: Path) -> None:
    workbook_dir = tmp_path / "workbook"
    workbook_dir.mkdir()
    source = workbook_dir / "Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v28.xlsx"
    source.touch()
    resolved = resolve_paths(tmp_path, None, None, None, None, None, "2026-12-01")
    assert resolved["workbook"] == source
    assert resolved["output"] != source
    with pytest.raises(ValueError):
        resolve_paths(tmp_path, source, source, None, None, None, "2026-12-01")


def test_next_free_path_keeps_free_name_and_increments_versions(tmp_path: Path) -> None:
    free = tmp_path / "Preisvergleich_aktualisiert_20261211_v2.xlsx"
    assert _next_free_path(free) == free
    free.touch()
    assert _next_free_path(free).name == "Preisvergleich_aktualisiert_20261211_v3.xlsx"
    (tmp_path / "Preisvergleich_aktualisiert_20261211_v3.xlsx").touch()
    assert _next_free_path(free).name == "Preisvergleich_aktualisiert_20261211_v4.xlsx"
    backup = tmp_path / "Preisvergleich.backup_20261211.xlsx"
    backup.touch()
    assert _next_free_path(backup).name == "Preisvergleich.backup_20261211_v2.xlsx"


def test_resolve_paths_numbers_a_second_run_on_the_same_day(tmp_path: Path) -> None:
    workbook_dir = tmp_path / "workbook"
    workbook_dir.mkdir()
    source = workbook_dir / "Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v28.xlsx"
    source.touch()
    first = resolve_paths(tmp_path, None, None, None, None, None, "2026-12-11")
    assert first["output"].name.endswith("_aktualisiert_20261211_v2.xlsx")
    first["output"].touch()
    first["backup"].touch()
    second = resolve_paths(tmp_path, None, None, None, None, None, "2026-12-11")
    assert second["output"].name.endswith("_aktualisiert_20261211_v3.xlsx")
    assert second["backup"].name.endswith(".backup_20261211_v2.xlsx")
    assert second["workbook"] == source
    explicit = first["output"]
    with pytest.raises(ValueError):
        resolve_paths(tmp_path, None, explicit, None, None, None, "2026-12-11")


def test_or_models_url_has_no_category_or_zdr_filter() -> None:
    assert "category=" not in OR_MODELS_URL
    assert "zdr" not in OR_MODELS_URL
    assert "max_price=2" in OR_MODELS_URL


def test_add_chart_formula_result_caches_accepts_max_axis_bound(tmp_path: Path) -> None:
    import re
    import zipfile

    import openpyxl
    from refresh_workbook import add_chart_formula_result_caches

    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "AA Intelligence vs OR Kosten"
    ws["C4"] = 0
    ws["E4"] = 10
    ws["G4"] = 0
    ws["I4"] = 70
    ws.cell(6, 19, 5.0)
    ws.cell(6, 20, 50.0)
    ws.cell(6, 22, 17.75)
    ws.cell(6, 23, 60.0)
    ws.cell(6, 14, '=IF(ISNUMBER(S6),S6,"")')
    ws.cell(6, 15, '=IF(ISNUMBER(T6),T6,"")')
    ws.cell(6, 25, '=IF(ISNUMBER(V6),V6,"")')
    ws.cell(6, 26, '=IF(ISNUMBER(W6),W6,"")')
    ws.cell(7, 16, "=$C$4")
    ws.cell(7, 17, "=$G$4")
    ws.cell(8, 16, "=MAX($E$4,MAX($V$6:$V$6))")
    ws.cell(8, 17, "=$I$4")
    path = tmp_path / "wb.xlsx"
    wb.save(path)

    add_chart_formula_result_caches(path)

    with zipfile.ZipFile(path) as archive:
        sheet_xml = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
    match = re.search(r'r="P8"[^>]*>.*?<v>([^<]*)</v>', sheet_xml, re.DOTALL)
    assert match is not None
    assert match.group(1) == "17.75"


def test_add_chart_formula_result_caches_accepts_self_closing_empty_v(tmp_path: Path) -> None:
    import re
    import zipfile

    import openpyxl
    from refresh_workbook import add_chart_formula_result_caches

    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "AA Intelligence vs OR Kosten"
    ws["C4"] = 0
    ws["E4"] = 10
    ws["G4"] = 0
    ws["I4"] = 70
    ws.cell(6, 19, 5.0)
    ws.cell(6, 20, 50.0)
    ws.cell(6, 22, 17.75)
    ws.cell(6, 23, 60.0)
    ws.cell(6, 14, '=IF(ISNUMBER(S6),S6,"")')
    ws.cell(6, 15, '=IF(ISNUMBER(T6),T6,"")')
    ws.cell(6, 25, '=IF(ISNUMBER(V6),V6,"")')
    ws.cell(6, 26, '=IF(ISNUMBER(W6),W6,"")')
    ws.cell(7, 16, "=$C$4")
    ws.cell(7, 17, "=$G$4")
    ws.cell(8, 16, "=MAX($E$4,MAX($V$6:$V$6))")
    ws.cell(8, 17, "=$I$4")
    path = tmp_path / "wb-selfclosing.xlsx"
    wb.save(path)

    # openpyxl without lxml (ElementTree writer) emits empty cached values as
    # <v/> instead of <v></v>. Rewrite the saved sheet to cover that form.
    with zipfile.ZipFile(path) as archive:
        entries = {name: archive.read(name) for name in archive.namelist()}
    sheet_xml, replacements = re.subn(
        r"</f><v(?:\s*/>|></v>)", "</f><v/>", entries["xl/worksheets/sheet1.xml"].decode("utf-8")
    )
    assert replacements >= 1
    entries["xl/worksheets/sheet1.xml"] = sheet_xml.encode("utf-8")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)

    add_chart_formula_result_caches(path)

    with zipfile.ZipFile(path) as archive:
        result_xml = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
    match = re.search(r'r="P8"[^>]*>.*?<v>([^<]*)</v>', result_xml, re.DOTALL)
    assert match is not None
    assert match.group(1) == "17.75"
    assert "<v/>" not in result_xml


def test_model_effort_non_reasoning_variants_are_none() -> None:
    assert model_effort("model Non-reasoning version") == "none"
    assert model_effort("model non_thinking") == "none"
    assert model_effort("model Non Thinking") == "none"
    assert model_effort("model reasoning") == "reasoning"
    assert model_effort("model thinking") == "reasoning"


def test_model_identity_key_drops_non_reasoning() -> None:
    assert model_identity_key("TestModel 1B Non-reasoning") == model_identity_key("TestModel 1B")
    assert model_identity_key("TestModel 1B non_thinking") == model_identity_key("TestModel 1B")


def test_model_identity_key_drops_it_token() -> None:
    assert model_identity_key("Gemma 4 26B A4B IT") == model_identity_key("Gemma 4 26B A4B")


def test_or_identity_effort_ignores_display_name_publisher() -> None:
    model = {
        "id": "thinkingmachines/inkling-small",
        "canonical_slug": "thinkingmachines/inkling-small",
        "name": "Thinking Machines: Inkling Small",
    }
    assert or_identity(model)[1] == "unspecified"


def test_or_identity_effort_detects_thinking_tail() -> None:
    model = {
        "id": "vendor/some-model-thinking",
        "canonical_slug": "vendor/some-model-thinking",
        "name": "Some Model",
    }
    assert or_identity(model)[1] == "reasoning"


def test_build_aa_or_matches_primary_hit_unchanged() -> None:
    aa = {
        "slug": "deepseek-v4-1-flash",
        "name": "DeepSeek V4.1 Flash",
        "model_creator": {"name": "DeepSeek"},
    }
    or_model = {
        "id": "deepseek/deepseek-v4.1-flash",
        "canonical_slug": "",
        "name": "DeepSeek V4.1 Flash",
    }
    assert build_aa_or_matches([aa], [or_model])[id(aa)] == [or_model]


def test_aa_identity_prefers_numeric_release_suffix_from_name() -> None:
    from refresh_workbook import aa_identity

    deepseek = {
        "slug": "deepseek-v4-1-flash",
        "name": "DeepSeek V4.1 Flash 1214 (Max)",
        "model_creator": {"name": "DeepSeek"},
    }
    assert aa_identity(deepseek)[0] == "deepseekv41flash1214"
    command = {
        "slug": "command-a-plus",
        "name": "Command A+",
        "model_creator": {"name": "Cohere"},
    }
    assert aa_identity(command)[0] == "commandaplus"


def test_build_aa_or_matches_keeps_deepseek_release_versions_apart() -> None:
    aa_1214 = {
        "slug": "deepseek-v4-1-flash",
        "name": "DeepSeek V4.1 Flash 1214 (Max)",
        "model_creator": {"name": "DeepSeek"},
    }
    aa_1017 = {
        "slug": "deepseek-v4-1-flash-1017",
        "name": "DeepSeek V4.1 Flash 1017 (Max)",
        "model_creator": {"name": "DeepSeek"},
    }
    or_1214 = {
        "id": "deepseek/deepseek-v4.1-flash-1214",
        "canonical_slug": "deepseek/deepseek-v4.1-flash-20261214",
        "name": "DeepSeek: DeepSeek V4.1 Flash 1214",
    }
    or_1017 = {
        "id": "deepseek/deepseek-v4.1-flash-1017",
        "canonical_slug": "deepseek/deepseek-v4.1-flash-20261017",
        "name": "DeepSeek: DeepSeek V4.1 Flash 1017",
    }
    or_0910 = {
        "id": "deepseek/deepseek-v4.1-flash",
        "canonical_slug": "deepseek/deepseek-v4.1-flash-20260910",
        "name": "DeepSeek: DeepSeek V4.1 Flash",
    }
    matches = build_aa_or_matches([aa_1214, aa_1017], [or_1214, or_1017, or_0910])
    assert matches[id(aa_1214)] == [or_1214]
    assert matches[id(aa_1017)] == [or_1017]


def test_build_aa_or_matches_provider_alias_fallback() -> None:
    aa = {
        "slug": "nvidia-nemotron-3-ultra-550b-a55b",
        "name": "Nemotron 3 Ultra 550B A55B",
        "model_creator": {"name": "NVIDIA"},
    }
    or_model = {
        "id": "nvidia/nemotron-3-ultra-550b-a55b",
        "canonical_slug": "",
        "name": "Nemotron 3 Ultra 550B A55B",
    }
    assert build_aa_or_matches([aa], [or_model])[id(aa)] == [or_model]


def test_build_aa_or_matches_trailing_zero_fallback() -> None:
    aa = {
        "slug": "mistral-large-4",
        "name": "Mistral Large 4",
        "model_creator": {"name": "Mistral AI"},
    }
    or_model = {
        "id": "mistralai/mistral-large-4-0",
        "canonical_slug": "",
        "name": "Mistral Large 4",
    }
    assert build_aa_or_matches([aa], [or_model])[id(aa)] == [or_model]


def test_build_aa_or_matches_ambiguous_fallback_no_match() -> None:
    aa = {
        "slug": "mistral-large-4",
        "name": "Mistral Large 4",
        "model_creator": {"name": "Mistral AI"},
    }
    or_models = [
        {"id": "mistralai/mistral-large-4-0", "canonical_slug": "", "name": "Mistral Large 4"},
        {"id": "mistralai/mistral-large-40", "canonical_slug": "", "name": "Mistral Large 40"},
    ]
    assert build_aa_or_matches([aa], or_models)[id(aa)] == []


def test_pareto_frontier_helper() -> None:
    from refresh_workbook import pareto_frontier

    candidates = [
        (0.0, 41, "free", 1),
        (0.00025, 24, "solar", 2),
        (0.017754, 51, "terra", 3),
        (0.017754, 40, "dup", 4),
    ]
    frontier = pareto_frontier(candidates)
    assert [item[3] for item in frontier] == [1, 3]
    assert [item[2] for item in frontier] == ["free", "terra"]


def test_or_identity_keys_primary_then_tail_deduped() -> None:
    from refresh_workbook import or_identity_keys

    command = {
        "id": "cohere/command-a-plus",
        "canonical_slug": "cohere/command-a-plus-05-2026",
        "name": "Command A+",
    }
    assert or_identity_keys(command) == ["commandaplus052026", "commandaplus"]

    haiku = {
        "id": "anthropic/claude-haiku-4.5",
        "canonical_slug": "anthropic/claude-4.5-haiku-20251001",
        "name": "Claude Haiku 4.5",
    }
    assert or_identity_keys(haiku) == ["claude45haiku", "claudehaiku45"]

    plain = {
        "id": "deepseek/deepseek-v4.1-flash",
        "canonical_slug": "",
        "name": "DeepSeek V4.1 Flash",
    }
    assert or_identity_keys(plain) == ["deepseekv41flash"]


def test_build_aa_or_matches_tail_key_when_canonical_has_date_rest() -> None:
    aa = {
        "slug": "command-a-plus",
        "name": "Command A+",
        "model_creator": {"name": "Cohere"},
    }
    or_model = {
        "id": "cohere/command-a-plus",
        "canonical_slug": "cohere/command-a-plus-05-2026",
        "name": "Command A+",
    }
    assert build_aa_or_matches([aa], [or_model])[id(aa)] == [or_model]


def test_build_aa_or_matches_canonical_key_deduped_to_one_option() -> None:
    aa = {
        "slug": "claude-4-5-haiku",
        "name": "Claude Haiku 4.5",
        "model_creator": {"name": "Anthropic"},
    }
    or_model = {
        "id": "anthropic/claude-haiku-4.5",
        "canonical_slug": "anthropic/claude-4.5-haiku-20251001",
        "name": "Claude Haiku 4.5",
    }
    matches = build_aa_or_matches([aa], [or_model])[id(aa)]
    assert matches == [or_model]


def test_short_context_models_keeps_plain_and_dated_tail() -> None:
    plain = {
        "id": "deepseek/deepseek-v4.1-flash",
        "canonical_slug": "deepseek/deepseek-v4.1-flash-20260910",
        "name": "DeepSeek V4.1 Flash",
        "context_length": 1048576,
    }
    dated = {
        "id": "deepseek/deepseek-v4.1-flash-1017",
        "canonical_slug": "deepseek/deepseek-v4.1-flash-20261017",
        "name": "DeepSeek V4.1 Flash 1017",
        "context_length": 1048576,
    }
    result = short_context_models([plain, dated])
    assert {model["id"] for model in result} == {plain["id"], dated["id"]}


def test_short_context_models_keeps_plain_and_tee_variant() -> None:
    plain = {
        "id": "z-ai/glm-5.3-flash",
        "canonical_slug": "z-ai/glm-5.3-flash-20260826",
        "name": "GLM-5.3 Flash",
        "context_length": 1048576,
    }
    tee = {
        "id": "z-ai/glm-5.3-flash:tee",
        "canonical_slug": "z-ai/glm-5.3-flash-20260826",
        "name": "GLM-5.3 Flash (TEE)",
        "context_length": 1048576,
    }
    result = short_context_models([plain, tee])
    assert {model["id"] for model in result} == {plain["id"], tee["id"]}


def _cost_profile_report(grain: str) -> dict:
    profile = {
        "rows": 10,
        "task_share": 0.5,
        "average_tokens_per_task": {"input_uncached": 100.0, "cache": 0.0, "output": 20.0},
        "actual_cost": {
            "cost_total_average_usd_per_row": 0.1,
            "cost_total_sum_usd": 1.0,
            "cost_share_of_observed_total": 0.5,
            "cache_cost_adjustment_sum_usd": None,
        },
    }
    return {
        "grain": grain,
        "input": "explorer.csv",
        "date_range": {"min": "2026-07-01", "max": "2026-12-01"},
        "weighted_cost_profile": {
            "profiles": {"without_cache": dict(profile), "with_cache": dict(profile)},
            "standard_task_uncached_tokens": {
                "without_cache": 100.0,
                "with_cache": 80.0,
                "source": "derived from joined explorer requests",
            },
            "actual_cost_reconciliation": {
                "observed_average_cost_usd_per_task": 0.1,
                "observed_total_cost_usd": 2.0,
            },
        },
        "billing_reconciliation": {
            "observed_log_cost_total_usd": 2.0,
            "provided_account_consumption_usd": 116.0,
            "status": "deviates_from_user_reported_total",
        },
    }


def test_build_cost_profile_explorer_requests_labels() -> None:
    import openpyxl
    from refresh_workbook import build_cost_profile

    wb = openpyxl.Workbook()
    build_cost_profile(wb, _cost_profile_report("explorer_requests"))
    ws = wb["Kostenprofil OpenRouter"]
    assert ws["B7"].value == "Aufgaben"
    assert ws["C7"].value == "Aufgabenanteil"
    assert ws["H7"].value == "Ist-Kosten je Aufgabe"
    assert "request-gewichtet" in str(ws["A3"].value)
    assert "Analytics-API" in str(ws["A3"].value)
    assert "Standard-Aufgabengröße uncached:" not in str(ws["B12"].value)

    wb2 = openpyxl.Workbook()
    build_cost_profile(wb2, _cost_profile_report("explorer_aggregate"))
    ws2 = wb2["Kostenprofil OpenRouter"]
    assert ws2["B7"].value == "Aggregatzeilen"
    assert "Standard-Aufgabengröße uncached:" in str(ws2["B12"].value)


def test_short_context_models_identical_tail_keeps_shortest() -> None:
    longer = {
        "id": "deepseek/deepseek-v4.1-flash",
        "canonical_slug": "deepseek/deepseek-v4.1-flash-20260910",
        "name": "DeepSeek V4.1 Flash",
        "context_length": 262144,
    }
    shorter = {
        "id": "~deepseek/deepseek-v4.1-flash",
        "canonical_slug": "deepseek/deepseek-v4.1-flash-20260910",
        "name": "DeepSeek V4.1 Flash",
        "context_length": 131072,
    }
    assert short_context_models([longer, shorter]) == [shorter]


def test_model_effort_qwen_max_is_product_tier_not_effort() -> None:
    assert model_effort("qwen3.8-max Qwen3.8 Max") == "unspecified"
    assert model_effort("qwen3.8-max Qwen3.8 Max (High)") == "high"
    assert model_effort("Qwen4 Max (Xhigh)") == "xhigh"
    assert model_effort("some-model-max") == "max"


def test_short_context_models_keeps_plain_and_free_variant() -> None:
    plain = {
        "id": "vendor/some-model",
        "canonical_slug": "vendor/some-model-20260101",
        "name": "Some Model",
        "context_length": 131072,
    }
    free = {
        "id": "vendor/some-model:free",
        "canonical_slug": "vendor/some-model-20260101",
        "name": "Some Model",
        "context_length": 131072,
    }
    result = short_context_models([plain, free])
    assert {model["id"] for model in result} == {plain["id"], free["id"]}


def _chart_workbook(*, profile_complete: bool):
    import openpyxl

    wb = openpyxl.Workbook()
    source = wb.active
    assert source is not None
    source.title = "Vergleich Marktplätze"
    source["A4"] = "Model / Variante"
    source["D4"] = "AA Intelligence"
    source["E4"] = "OpenRouter Input $/1M"
    source["F4"] = "OpenRouter Output $/1M"
    source["G4"] = "OpenRouter Cached Read $/1M"
    source["A5"] = "Some Model"
    source["D5"] = 50.0
    source["E5"] = 1.0
    source["F5"] = 2.0
    source["G5"] = 0.5
    profile = wb.create_sheet("Kostenprofil OpenRouter")
    profile["C8"] = 0.5
    profile["C9"] = 0.5 if profile_complete else None
    profile["E8"] = 100.0
    profile["F8"] = 0.0
    profile["G8"] = 20.0
    profile["E9"] = 100.0
    profile["F9"] = 10.0
    profile["G9"] = 20.0
    return wb


def test_rebuild_chart_incomplete_profile_skips_with_note() -> None:
    wb = _chart_workbook(profile_complete=False)

    result = rebuild_aa_intelligence_cost_chart(wb)

    assert result == {"intelligence_rows": 0, "pareto_points": 0, "pareto_free_points": 0}
    from typing import Any, cast

    chart_ws = wb["AA Intelligence vs OR Kosten"]
    assert not cast(Any, chart_ws)._charts
    assert any("Kostenprofil unvollstaendig" in str(value or "") for row in chart_ws.values for value in row)


def test_rebuild_chart_complete_profile_counts_eligible_row() -> None:
    wb = _chart_workbook(profile_complete=True)

    result = rebuild_aa_intelligence_cost_chart(wb)

    assert result["intelligence_rows"] == 1
    assert result["pareto_points"] == 1
