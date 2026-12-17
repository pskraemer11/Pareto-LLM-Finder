---
name: monthly-price-benchmark-workbook
description: "Refresh, review, and quality-gate the weekly workbook that joins OpenRouter prices with the Artificial Analysis Intelligence Index in one table, highlights the Pareto models, and keeps standalone LM Studio main models in a separate area. Use for the recurring price/benchmark workbook workflow, not for arbitrary spreadsheet editing."
---

# Weekly Price and Benchmark Workbook

Use this skill whenever the weekly model price/benchmark workbook is reviewed or refreshed. The canonical project folder is `$HOME\Python-Projekte\automatisierter Benchmark-Abgleich`; its Pflichtenheft copy is `docs\Zusammenfassung Monatlicher Preis- und Benchmark-Abgleich.md`, and durable decisions are in `docs/adr/` (the local file `PLANUNG.md` is not versioned). The operative requirements are condensed in [references/policy.md](references/policy.md). This skill now lives inside the project; there is no global copy.

Für alle Windows-LibreOffice-/XLSX-Prüfungen gilt zusätzlich die gemeinsame Referenz `$HOME/.agents/references/libreoffice-windows-runtime.md`: `soffice.com`/`soffice.exe`, `program\python.exe` und `python-core-*` dynamisch auflösen, geerbte `PYTHONHOME`/`PYTHONPATH` nur temporär für `soffice` entfernen, den LibreOffice-eigenen Python-Interpreter für UNO verwenden und ein isoliertes Benutzerprofil verwenden. Niemals globale Python-Variablen verändern.

## Operating modes

Choose one mode from the request:

- **Review:** read-only inspection of the named workbook; produce a findings report and do not overwrite it.
- **Refresh:** create a byte-identical backup and a separate working copy, then update only evidence-backed cells.
- **Validate:** reopen the produced workbook and run all structural, provenance, formula, ZIP, and render checks.

If the request says both review and refresh, complete the review first, then refresh only the explicitly authorized working copy. Never silently overwrite the original.

## XLSX editing and calculation route

For this Windows environment, LibreOffice Calc through UNO is the default calculation and native-chart route. Microsoft Excel is not installed and must not be proposed as a dependency. Keep the source unchanged and do all Calc saves on the separate working copy.

Use openpyxl for read-only inventory and checks. Do not perform a full openpyxl load/save roundtrip on the existing chart-rich workbook by default: openpyxl does not calculate formulas, may discard saved result caches, and may not preserve every drawing feature. For a narrow, well-understood change to specific XLSX package parts, a backed-up OOXML patch may be safer; reopen and validate that copy in Calc afterward. Any changed formula or dependent input must be recalculated in Calc/UNO with `calculateAll()`, saved, closed, and reopened before its result is accepted.

The UNO `XCalculatable` interface is included with LibreOffice. For chart and PDF visual verification, follow the ordered checks of the shared LibreOffice reference; a blank or misbound capture must be diagnosed through document identity, target sheet, chart objects, and print area, then cross-checked with an independent PDF export.

## Required inputs

Resolve current paths before acting. The source workbook is the newest dated working copy in `workbook\`; `python automation/refresh_workbook.py --dry-run` prints the exact source, backup, and target paths. Never overwrite the source.

Write only inside the canonical project folder: the working copy, snapshots, review reports and the automation memory. Do not create, modify or read files outside it, in particular nothing under `Documents`. There is no external publication step. Keep dated file names for traceability and never overwrite an existing version. Do not commit or push from a run; leave the changed files unversioned for the user's review (commit and push only on explicit instruction). A failed check is reported and does not abort the run; name the check result in the report.

Sources:

- Artificial Analysis free-model JSON API with `ARTIFICIAL_ANALYSIS_API_KEY`, endpoint `https://artificialanalysis.ai/api/v2/language/models/free`. Read every page until `has_more` is false; validate schema, index version, timestamps, URL, and hash. Artificial Analysis no longer publishes a Coding Index or an Agentic Index: both fields are always `null` and must not be requested from any transport.
- OpenRouter `/api/v1/models` with `OPENROUTER_API_KEY` for exact model IDs and prices. For this evaluation use the **whole catalog**: do not pass `category=programming` and do not pass `zdr=true`. The user has chosen the account-level option "Safe Data Retention" at OpenRouter; that is not a catalog filter. `max_price=2` caps the catalog at a prompt price of 2 USD per 1M tokens (user decision, 2026-12-11); raise it only deliberately, because it changes the Pareto universe.
- OpenRouter activity exports under `data\OpenRouter\`, including the monthly token and cost CSVs. The cost CSV stores apostrophe-quoted decimals split across two columns (for example `'0` plus `003618'` means `0.003618`); parse it explicitly and reconcile against the user-reported total of **116 USD** for the full period. Request counts come from `POST /api/v1/analytics/query` (metric `request_count`, granularity `month`, REST field `time_range` in snake_case) with a management key (process environment, otherwise the Windows User or Machine registry); `python analysis/openrouter_explorer_profile.py --fetch-requests ...` writes `data/openrouter-requests-<range>.csv` and joins requests to explorer keys via the OpenRouter catalog snapshot. Weight profiles by request count and report the join coverage; token-weighted weighting is only the fallback without requests.
- The local inventory is a separate manual step outside the unattended weekly run: `automation/monthly-prompt.md` does not call `pwsh -NoProfile -File automation\list-models.ps1`, because its outputs go to the model root `D:\LLM-Modelle\Llama-GGUF` outside the project folder. It reports the source (`lms`, `api`, or `derived-from-filesystem`) in the inventory report. GUI and daemon cannot run simultaneously.
- Active identity and matching logic lives in `automation/refresh_workbook.py` (`model_identity_key`, `aa_identity`, `or_identity`, …). `external/benchmarks` is a local, non-versioned checkout (no submodule since 17.12.2026); it is optional and not imported by any active script. Taking over its logic was rejected on 11.12.2026 (see the local file `PLANUNG.md` §8, not versioned). Do not keep a second active implementation in this project.
- Hugging Face / Open LLM Leaderboard v2 only for missing comparable benchmark values, using the MATH Level 5 subset.

Never print, store, or place API keys in logs, snapshots, reports, workbooks, or skill files.

## Non-negotiable data rules

1. Use exact model identity as the join key. Keep provider ID, release, reasoning/effort variant, context variant, quantization, and format distinct. No fuzzy match, family inheritance, or base-price inheritance.
2. Keep `benchmark_source` separate from `transport_source`. Artificial Analysis remains the source when its data is transported by another service. Retain API URL, retrieval time, `as_of`, version, fallback level, and content hash.
3. Only the Artificial Analysis **Intelligence Index** is a primary benchmark. Coding and Agentic composites are out of scope because AA no longer publishes them; the Intelligence Index already carries a strongly weighted agentic-coding component. Knowledge indices are out of scope.
4. For mathematics prefer MATH-500, AIME 2025/2026 as actually reported, and optionally GPQA Diamond; GSM8K is not decisive. Keep names, years, subsets, and sources exact.
5. Missing, stale, non-comparable, or unauthenticated values stay blank with `unverified`, `stale`, `not comparable`, or `not updated`. Never use zero as a missing-value substitute except for an explicitly free price with its `:free` identity. For an explicitly free model whose prompt and completion prices are both exactly zero, cache-read and cache-write prices are also zero even when the API omits those fields, and the resulting task cost is zero. Missing cache prices on paid models stay unverified.
6. Use a single consolidated table for OpenRouter prices and AA Intelligence. Do not create OpenCode Zen/Go or OpenAI provider blocks; those sheets were removed by the user. AA-only rows without a price remain visible with empty cost cells.
7. Use explicit cost profiles and visible formulas for cost per task. The workbook must document the log period, sample size, task mix, calculation, units, outlier treatment, and refresh rule. A bare `10*cached_read` is non-conformant. Only comparable rows enter the Pareto frontier, and Pareto models are visibly highlighted in the consolidated table.

## Required workflow

1. Inspect the workbook, project rules, current sources, and dirty state. Review mode changes nothing.
2. In refresh mode, create a byte-identical backup and a separate working copy. If the workbook is locked, create a new dated `_aktualisiert` copy plus a before-fill backup.
3. Fetch AA fully; validate pagination, unique IDs, row count, schema, index version, timestamp, URL, and hash.
4. Fetch the unfiltered OpenRouter catalog and prices. Select exact short-context variants locally; do not use `category=` or `zdr=` filters. Keep price and AA evidence in separate provenance fields.
5. The local LM Studio inventory is a separate manual step outside the weekly prompt (`automation/list-models.ps1`, outputs outside the project folder); `refresh_workbook.py` does not read it and keeps the previous local area with `not updated`.
6. Update only exact matches. Preserve old values in sections that cannot be refreshed and mark freshness/status.
7. Build one table with AA Intelligence plus input, cache, output, and task cost. Highlight the Pareto models. Preserve useful formulas/styles and add provenance columns in a layout-preserving way.
8. Recompute the cost profile from the current OpenRouter CSV exports before changing cost formulas. Parse the split-decimal cost CSV explicitly. Document the derivation and reconcile the period total against 116 USD; report any difference instead of forcing the numbers to match.
9. Run the deterministic review helper:

   `python skills/monthly-price-benchmark-workbook/scripts/review_workbook.py --workbook <path> --report <report.json>`

10. Reopen with `openpyxl`, inspect cell types/formulas, scan error tokens, check ZIP integrity, and recalculate/render a copy with LibreOffice through the shared runtime procedure. A missing runtime or failed output check is not a passed recalculation.
11. Report exact paths, hashes, data dates, source counts, changed sections, stale sections, unresolved rows, gate status, and final run status.

## Gate semantics

Use differentiated gates:

- **Run-blocking:** failed backup, unreadable/corrupt workbook, failed reopen or ZIP check, newly introduced formula/structure error, secret exposure, ambiguous output join, or no defensible primary benchmark basis.
- **Section-level:** a missing key, OpenRouter error, LM Studio inventory error, HF failure, or one unavailable benchmark family blocks only that section and yields `PARTIAL_SUCCESS`.
- **Row/ranking-level:** missing benchmark/cache/version/base-model evidence excludes only the affected row; it does not abort the run.
- **Warnings:** dynamic rankings, optional cache fields, or unavailable LibreOffice rendering are `qa_pending`; do not report full `SUCCESS` without a render check.

Allowed final statuses are `SUCCESS`, `PARTIAL_SUCCESS`, `NO_UPDATE`, and `FAILED`. For a requested chart/table change, a wrong-sheet or blank render must be diagnosed through the ordered LibreOffice checks and an independent PDF export; it is neither proof of corruption nor a passing visual check.

## Review output

Summarize workbook grain, sheet structure, dates, source coverage, and local-model coverage; give exact evidence for completeness, identity, provenance, freshness, formula, ZIP, and render checks; list findings with severity, confidence, impact, and smallest remediation; state whether the workbook is conformant, partially conformant, or non-conformant; and distinguish skill changes from workbook-refresh changes.

Do not claim conformance merely because the workbook opens. Structural integrity and semantic conformance are separate checks.
