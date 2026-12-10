"""Pure-helper tests for automation/refresh_workbook.py (no IO, no network)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))

from refresh_workbook import (
    _default_source_workbook,
    _find_latest_snapshot,
    compatible_effort,
    currency_number_format,
    identity_label,
    is_long_context,
    is_numeric_cell_value,
    model_effort,
    model_identity_key,
    normalize,
    price_values,
    provider_key,
    resolve_paths,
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


def test_default_source_workbook_falls_back_when_no_dated_copy(tmp_path: Path) -> None:
    (tmp_path / "workbook").mkdir()
    assert _default_source_workbook(tmp_path).name == "Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx"


def test_find_latest_snapshot_searches_subdirectories(tmp_path: Path) -> None:
    nested = tmp_path / "OpenRouter"
    nested.mkdir()
    snapshot = nested / "openrouter-models-snapshot-20261013.json"
    snapshot.write_text("{}", encoding="utf-8")
    assert _find_latest_snapshot(tmp_path, ("openrouter-models-snapshot-*.json",)) == snapshot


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
