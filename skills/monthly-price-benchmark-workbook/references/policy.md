# Pflichtenheft: wöchentlicher Preis- und Benchmark-Abgleich

This reference is the compact operational form of the user's target document `Zusammenfassung Monatlicher Preis- und Benchmark-Abgleich.md`, updated with the decisions of 10.12.2026 and 17.12.2026 (weekly cycle, active identity logic in `automation/refresh_workbook.py`; durable decisions are in `docs/adr/`, the local `PLANUNG.md` is not versioned).

## Target workbook

The active table joins **OpenRouter model IDs and prices** with the **Artificial Analysis Intelligence Index** in one view: exact model ID, Intelligence score, input/cache/output prices, task cost, and a visible Pareto highlight. AA-only rows without an exact OpenRouter price remain visible with empty cost cells; nothing is guessed. There are no OpenCode Zen/Go or OpenAI provider blocks. Standalone LM Studio main models stay in a separate area and are not mixed into the external comparison. Preserve the existing layout and never replace a missing or incomparable value with a guess, fuzzy match, inherited base-model value, or zero.

## Evidence hierarchy

1. Artificial Analysis official JSON API is the primary benchmark source. Load all pages and validate schema, `has_more=false`, unique IDs, count, index version, retrieval timestamp, URL, and content hash.
2. Only the **Intelligence Index** is used. Artificial Analysis no longer publishes a Coding Index or an Agentic Index; both fields are always `null`, including through any transport. The Intelligence Index already has a strongly weighted agentic-coding component. Knowledge indices are out of scope.
3. OpenRouter `/api/v1/models` supplies model IDs and prices. Use the **whole catalog**: no `category=programming` and no `zdr=true` query filter. The user has chosen "Safe Data Retention" at the account level; that is not a catalog parameter. `max_price=2` caps the catalog at a prompt price of 2 USD per 1M tokens (user decision, 2026-12-11).
4. OpenRouter-native benchmark evidence is not a substitute for AA Intelligence.
5. Hugging Face is a fallback only when AA does not provide a comparable value. Use Open LLM Leaderboard v2 MATH Level 5 for the math fallback.

## Shared identity logic

- The active identity and matching logic lives in `automation/refresh_workbook.py` (`model_identity_key`, `aa_identity`, `or_identity`, etc.); do not introduce a second active implementation in the project.
- `external/benchmarks` is a local, gitignored checkout of the canonical project folder; it is not a git submodule (removed on 17.12.2026 before publication). No active script imports it, and the refresh does not need it; taking over its logic was rejected on 11.12.2026 (see the local file `PLANUNG.md` §8, not versioned). The Benchmarks project is not written to from here.
- `data/model_registry.yaml` is not part of the checkout (it contains concrete user paths and cannot be versioned under the privacy gate). It is not read by the active refresh.

## Output scope

- The run writes only inside the canonical project folder: working copies under `workbook/`, snapshots under `data/`, review reports under `review/`, the automation memory under `automation/`, and archived superseded files under `archive/`.
- There is no external publication step. No file under the user's `Documents` folder is created, modified or read; the user collects the result from the project folder.
- Keep dated file names for traceability and never overwrite an existing version. Superseded versions are archived, not deleted.

## Inventory and Artificial Analysis access

- The local inventory is a separate manual step outside the unattended weekly run: `automation/monthly-prompt.md` does not call it because its outputs are written outside the project folder. Refresh it manually with `pwsh -NoProfile -File automation\list-models.ps1` (canonical copy in the versioned project folder; outputs still go to `D:\LLM-Modelle\Llama-GGUF`). It writes `gguf-liste.txt`, `model-list.json`, and `artificial-analysis-models.json`. Report the model-list source (`lms`, `api`, or `derived-from-filesystem`); a derived list replaces the file list, not the LM Studio internals. `lms ls --json` needs a running `llmster` daemon (logon task `LLMStudio Daemon (llmster)` → `automation/start_llmster_daemon.ps1`). GUI and daemon are mutually exclusive.
- The Artificial Analysis free endpoint is `https://artificialanalysis.ai/api/v2/language/models/free` and must be read completely (all pages until `has_more` is false). The legacy `/api/v2/data/*` paths retire and answer HTTP 410.
- Copy the raw AA dataset into the canonical project folder (`data/artificial-analysis-models_<JJJJMMTT>.json`) and record endpoint, retrieval time, tier, index version, page count, record count, and SHA-256.

## Local inventory

- The LM Studio inventory files live at `D:\LLM-Modelle\Llama-GGUF\model-list.json` and `D:\LLM-Modelle\Llama-GGUF\gguf-liste.txt`. The older path `D:\LLM-Modelle\models\...` does not exist and must not be used.
- The local LM Studio API `http://localhost:1234/api/v1/models` answers HTTP 401 without a configured API key. Treat it as an optional extra source, never as a gate.
- Reconcile both files, report counts before and after the join, and state the ratio explicitly.
- Each run reflects the data state of its run date. Earlier weekly states are not reconstructed.

## Benchmark policy

- Main priority: AA Intelligence Index only. Coding and Agentic indices are out of scope because AA no longer publishes them.
- Math fields: MATH-500, exact AIME 2025/2026 as reported, and optional GPQA Diamond; GSM8K is not a decisive substitute.
- Preserve benchmark name, dataset/subset, version, year, source, model identity, and retrieval date exactly.
- Do not aggregate incomparable tests into a single score without a documented formula and exclusion rule.

## Identity and provenance

The join grain is the exact provider/model variant. Preserve provider ID, source model ID, release/date variant, reasoning/effort, context variant, quantization, format, and local runtime identity. Use the project's active identity and matching logic in `automation/refresh_workbook.py`.

Every source-backed value needs enough provenance to answer:

- which source and endpoint produced it;
- when it was retrieved and what `as_of`/version applied;
- whether the value is primary, transported fallback, or HF fallback;
- which exact model identity was matched;
- why it is blank, stale, unverified, or excluded when not comparable.

## Prices and cost profiles

Use one consolidated table for OpenRouter prices and AA Intelligence. OpenRouter model IDs and price components must be explicit, including `:free`, cache-read, and cache-write semantics. For an explicitly free model whose prompt and completion prices are both exactly zero, cache-read and cache-write prices are also zero even when the API omits those fields; the task cost is then zero. Missing cache prices on paid models remain unverified and produce no task cost. Use explicit task profiles with token assumptions and units for cost-per-task. An empirically derived coefficient from OpenRouter logs is allowed, but the workbook must name the log period, sample size, task mix, calculation, units, outlier treatment, and refresh rule. A formula such as `+10*cached_read` is non-conformant when that evidence is absent. Pareto membership requires comparable benchmark and price evidence, and Pareto rows are visibly highlighted.

The reproducible log analysis is `analysis/openrouter_token_profile.py` with outputs under `analysis/`. Use the current token and cost CSV exports under `data/OpenRouter/` (monthly buckets, period through 01.12.2026). Fetch request counts from the Analytics API (`POST /api/v1/analytics/query`, metric `request_count`, month granularity, `time_range` in snake_case) with a management key (process environment, otherwise User/Machine registry) and join them to the explorer keys via the OpenRouter catalog snapshot; weight the profiles by request count and report the join coverage. Token-weighted weighting is only the fallback when no requests are joined. The cost CSV stores apostrophe-quoted decimals split across two columns, so parse explicitly; a naive float conversion returns zero. Derive uncached input as `tokens_prompt - tokens_cached`, keep cache tokens separate, use reported completion tokens as output, and report reasoning tokens separately. Build no-cache and cache-active profiles, weight both by request count, keep request share and observed cost share separate, and reconcile the full-period total against the user-reported **116 USD**. Report any difference; never force the numbers to match. Treat signed `cost_cache` as an adjustment, not a positive cache price. Row-level medians are descriptive only. A measured token relation must not be silently converted into a price factor.

## Local models

Include only standalone main models from the LM Studio inventory. Do not add an ad-hoc blacklist; use the project's support-file and blacklist rules. Record exact identity, format, quantization, context length, and runtime facts where available. A hardware/whichllm recommendation sheet is not proof of local inventory coverage.

## Workbook and status gates

- In this Windows environment use LibreOffice Calc through UNO as the default calculation and native-chart route; Microsoft Excel is not installed and is not a workflow dependency. openpyxl is suitable for read-only inspection and simple/new cell-oriented workbooks, but not as a default full-file save path for the existing chart-rich workbook. A narrow OOXML patch is suitable only for a scoped package change; if an input or formula dependency changes, recalculate the working copy in Calc/UNO with `calculateAll()`, save, close, and reopen it.
- For chart QA follow the ordered procedure in the shared LibreOffice Windows runtime reference: confirm file and sheet identity, inspect chart objects and series ranges, recalculate if required, reopen, set a print area, export the expected PDF page, and visually inspect it. A wrong-sheet or blank capture is an unresolved export gate, not proof of chart corruption or a successful visual check.
- Before refresh: byte-identical backup and separate working copy.
- After refresh: openpyxl reopen, expected sheets and formulas, no new formula-error tokens, ZIP `testzip() is None`, and LibreOffice recalc/render check.
- Run-blocking errors: failed backup, unreadable/corrupt workbook, failed reopen/ZIP, secret exposure, ambiguous output join, or no defensible primary basis.
- Section errors: OpenRouter, LM Studio, or HF may remain stale and yield `PARTIAL_SUCCESS`.
- Row errors: missing benchmark/cache/version/base-model evidence exclude only that row/ranking and yield `unverified`/`not comparable`.
- Valid run statuses: `SUCCESS`, `PARTIAL_SUCCESS`, `NO_UPDATE`, `FAILED`.
