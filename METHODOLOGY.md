# Methodology – Weekly Price and Benchmark Comparison

Deutsch: [METHODOLOGY_de.md](METHODOLOGY_de.md)

This document describes the technical and methodological system of the project: where the data comes from, how models are matched, how cost per task is calculated, how the Pareto selection is produced, and which checks delimit a run. It supplements [README.md](README.md) (getting started, installation, operation) and the operative [Policy](skills/monthly-price-benchmark-workbook/references/policy.md) wherever a justification or a delimitation is needed; rules are not copied from the policy or skill, but linked.

The status and decisions of individual runs are in [CHANGELOG.md](CHANGELOG.md) (what was changed), in [automation/memory.md](automation/memory.md) (run evidence), and in `docs/adr/` (durable decisions). The local project files `PLANUNG.md`, `MEMORIES.md`, and `PROJECT_MANIFEST.md` are gitignored and not part of the published repository.

## 1. Data Sources and Collection

| Source              | Reference                                                          | Role in the comparison                                            |
| ------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------- |
| Artificial          | `https://artificialanalysis.ai/api/v2/language/models/free`        | Sole benchmark source; Intelligence Index only                    |
| Analysis, Free API  |                                                                    |                                                                   |
| OpenRouter catalog  | `https://openrouter.ai/api/v1/models?max_price=2`                  | Model IDs and prices; coverage in the "Identity and Matching"     |
| ↳                   |                                                                    | section                                                           |
| OpenRouter Explorer | Exports under `data/OpenRouter/`                                   | Token and cost profiles per month, model, and variant             |
| CSVs                |                                                                    |                                                                   |
| OpenRouter          | `POST https://openrouter.ai/api/v1/analytics/query`, metric        | Request counts for the request-weighted profile (optional, only   |
| Analytics API       | `request_count`                                                    | with `--fetch-requests`)                                          |
| LM Studio inventory | `automation/list-models.ps1`                                       | Separate local inventory files; the refresh does not read them    |
| ↳                   |                                                                    | and keeps the local sheet unchanged (`not updated`)               |

- **Artificial Analysis:** The Free Tier endpoint is read completely (all pages, until `has_more` is false). Only the Intelligence Index is used. Artificial Analysis no longer publishes a Coding Index or an Agentic Index; both fields are permanently `null` and are not requested from any transport. The Intelligence Index already contains a strongly weighted agentic-coding component.
- **OpenRouter catalog:** The fetch is unfiltered except for the price cap `max_price=2` (prompt price at most 2 USD per 1M tokens, decision of 11.12.2026). Neither `category=programming` nor `zdr=true` is passed. "Safe Data Retention" is a user account/guardrail setting, not a catalog filter; no invented API parameter is used. The cap delimits the universe of all Pareto statements (see sections 2 and 4).
- **Explorer CSVs and request profile:** Activity and cost exports are evaluated month by month. The cost CSV stores decimal values in two separate columns with apostrophes (e.g. `'0` plus `003618'` gives `0.003618`); a naive `float()` access yielded 0 and is therefore not permitted. The profile is reconciled against the user-reported total of 116 USD (result of the evaluation of 11.12.2026: 116.154197 USD; the difference is reported, not forced). Optionally, `analysis/openrouter_explorer_profile.py --fetch-requests` supplies the request counts per month/model/variant; the profile is then request-weighted, otherwise token-weighted. Join coverage is reported.
- **LM Studio inventory:** `automation/list-models.ps1` creates `gguf-liste.txt`, `model-list.json`, and `artificial-analysis-models.json` in the folder given by `-ModelsRoot` (the script's default is a machine-specific model directory outside the repository; set it explicitly for another environment). The script reports the source (`lms`, `api`, or `derived-from-filesystem`) in the inventory report. It is a separate manual step outside the unattended weekly run: `automation/monthly-prompt.md` does not call it because its outputs are written outside the project folder. GUI and daemon (llmster) do not run at the same time. `automation/refresh_workbook.py` does not read these files: every refresh keeps the previous local area and sets the status `not updated`.
- **Offline and fallbacks:** With `--offline`, `automation/refresh_workbook.py` reads the newest local snapshots from `data/` and sends no HTTP requests. In a live run, a fetch error (missing key, HTTP/JSON error, invalid data) aborts the direct refresh with an exception; it does not fall back automatically and does not produce partial coverage. A completed workbook then needs a separate manual run with `--offline` against existing snapshots. Missing or non-comparable values remain blank (`unverified`, `stale`, `not updated`); zero occurs only as the genuine price of an explicitly free model.
- **Snapshots and provenance:** Every fetched dataset is stored as a snapshot under `data/` (local and gitignored, private data; for Artificial Analysis with endpoint, retrieval time, page count, record count, and SHA-256). Every adopted field retains source, retrieval time, and match type; benchmark source and retrieval evidence remain separate.

### On the Role of `external/benchmarks`

The Benchmarks project lives locally under `external/benchmarks` and is no longer included as a Git submodule (removed on 17.12.2026 before publication); the folder is gitignored and not part of the repository. The active identity and matching logic lives in `automation/refresh_workbook.py` (its own functions `model_identity_key`, `aa_identity`, `or_identity`, etc.); no active script imports the local checkout, so the refresh does not need it. Taking over the former submodule logic was explicitly rejected on 11.12.2026 (see [CHANGELOG.md](CHANGELOG.md) and the local project file `PLANUNG.md` §8, not versioned). Policy, skill, and manifest texts follow the code again as of 17.12.2026.

## 2. Identity and Matching

The join of Artificial Analysis and OpenRouter is made via the **exact model identity**. There is no fuzzy matching and no family or base-price inheritance. Identity comprises provider, model base, version, annex/release, reasoning effort, and context variant; provider ID, release variant, effort, context, quantization, and format remain distinct.

Normalization in the code (`automation/refresh_workbook.py`):

- Generic tokens are removed (including `latest`, `preview`, `free`, `model`, `models`, `chat`, `instruct`, `instruction`, `it`); `it` is generic so that, e.g., Gemma `-it` variants yield the same base name.
- `non-reasoning` and `non-thinking` are read as a single token (effort `none`); no residual `non` remains in the identity key from the effort. Effort aliases (`minimal`/`minimum` → `min`, `medium`/`med` → `medium`, `thinking`/`reasoning` → `reasoning`, etc.) are in `EFFORT_ALIASES`.
- The OpenRouter effort is derived from the ID tail or the canonical slug, not from the display name (a company name such as "Thinking Machines" is not a reasoning effort).
- Provider and trailing-`0` fallbacks (e.g. an AA name without a creator token, or `mistral-large-4` against `mistral-large-4-0`) run only as a fallback with a uniqueness guard: exactly one distinct OpenRouter ID, otherwise fail-closed with no match.
- Qwen-Max exception: For Qwen models (Qwen3.x/Qwen4), `Max` is the product name, not a reasoning effort; an additionally stated effort in parentheses (High/Xhigh/Non-reasoning) still applies. For other models, `max` remains an effort.
- Variant suffixes after the colon are not folded to "plain": `:free` and the plain variant of the same model remain separate groups (like `:tee`), so that the 0 USD variant is not displaced by the paid variant.
- OpenRouter models are indexed under the canonical slug **and** under the ID tail; the short-context grouping separates by ID variant. Long-context markers (`:extended`, `:long`, `-long-context`, etc. in `LONG_CONTEXT_MARKERS`) are kept as separate variants.

AA rows without an exact OpenRouter price remain visible (AA-only rows with empty cost cells); nothing is estimated. The price cap `max_price=2` delimits the catalog universe: models above the cap are not in the comparison, and every Pareto statement applies only to this universe. The footnote in the sheet `Vergleich Marktplätze` states this explicitly.

## 3. Metrics and Task Costs

Prices come from OpenRouter as USD per token and are reported per 1M tokens in separate columns: Input, Cached Read, Cached Write, and Output. Task costs are a weighted sum over an empirical task profile in which no-cache and with-cache tasks are weighted separately by their shares. Token relations from the logs are not silently converted into price factors; every relation used is documented in the sheet `Kostenprofil OpenRouter` with period, sample, task mix, units, and refresh rule.

| Price component | Column in `Vergleich Marktplätze` | Note                                                                                           |
| --------------- | --------------------------------- | ---------------------------------------------------------------------------------------------- |
| Input           | `OpenRouter Input $/1M`           | Price per 1M uncached input tokens                                                             |
| Cached Read     | `OpenRouter Cached Read $/1M`     | Read cache tokens; if the price is missing for paid models, the row remains without task costs |
| Cached Write    | `OpenRouter Cached Write $/1M`    | Written cache tokens; 0 for explicitly free models                                             |
| Output          | `OpenRouter Output $/1M`          | Price per 1M output tokens                                                                     |

- The single computation site is `weighted_task_cost(input, output, cache_read, profile_ws)` in `automation/refresh_workbook.py`. The visible sheet formula `weighted_formula` mirrors the same calculation; chart and table use the same core instead of recomputing independently.
- Profile guard: The cost profile's required cells (`C8`, `C9`, `E8`, `G8`, `E9`, `F9`, `G9`) must be filled numerically. If a value is missing, the function returns no result (blank cell), and the chart is skipped with a visible note instead of aborting with an exception.
- Computation is per 1M tokens (`/1_000_000` in the function); the inputs are the prices in USD per 1M tokens, and the profile parameters are token shares per task.
- **Free-price rule:** If prompt and output prices are exactly 0 (explicitly free model, e.g. with `:free` identity), cache-read and cache-write prices are also 0 when the API provides no cache fields; the task costs are then 0. A paid model with a missing cache price, by contrast, remains without task costs (`unverified`). Nothing is ever estimated.
- Visible formula cells store no result caches. The workbook sets `fullCalcOnLoad`/`forceFullCalc`, so Calc/Excel calculates formula values itself when opening; openpyxl alone does not calculate. Only the hidden chart helper cells receive stored result caches (`add_chart_formula_result_caches`).

### Task Profile and Cost Formula

The empirical task profile is request-weighted from the OpenRouter Explorer CSV exports (period 2026-07-01 to 2026-12-01; log source `explorer_total_costs_2026-06-30_2026-12-10.csv`, 70 rows, `cost_total` 116.154197 USD). Of 37,399 matched requests, 445 (1.19 %) are tasks without cache and 36,954 (98.81 %) are tasks with cache:

| Profile       | Requests | Task share   | Uncached input (E) | Cache read (F) | Output (G) | Cache share of prompt | Observed cost per task (H) |
| ------------- | -------: | ------------ | -----------------: | -------------: | ---------: | --------------------: | -------------------------: |
| Without cache | 445      | 1.19 % (C8)  | 1,031.1            | 0              | 13.6       | 0 %                   | 0.000320 USD               |
| With cache    | 36,954   | 98.81 % (C9) | 6,014.6            | 141,194.3      | 488.5      | 95.91 %               | 0.002582 USD               |

The shares in cells `C8`/`C9` are 0.011899 and 0.988101. In the cache profile, cache-read tokens outnumber uncached input tokens by 23.48 to 1; the cache share of prompt tokens (uncached input + cache read) is 95.91 %, the uncached share 4.09 %. Across all requests, the report totals about 5.52 billion prompt tokens (95.6 % cache, 241.2 million uncached) and about 18.5 million completion tokens. Output has far fewer tokens than input and cache read but remains price-relevant.

Cost per task for a price vector (`P_in`, `P_out`, `P_cache_read` in USD per 1M tokens) is:

```text
Cost/task = C8 · (E8 · P_in + G8 · P_out) / 1,000,000
          + C9 · (E9 · P_in + F9 · P_cache_read + G9 · P_out) / 1,000,000
```

Here `C8`/`C9` are the task shares and `E`/`F`/`G` are the average tokens per task from `Kostenprofil OpenRouter` (cells `C8`, `C9`, `E8`, `G8`, `E9`, `F9`, `G9`). `weighted_task_cost` and the visible sheet formula `weighted_formula` implement exactly this sum. The cached-write price (column H) is currently not included in task costs because the profile carries no cache-write token volume; it remains stored as a price field.

For the Pareto relation Intelligence/task costs, the denominator task costs is therefore as decisive as the numerator Intelligence: a lower input price alone does not necessarily lower task costs when output or cache-read prices are higher and the usage profile contains many cache tokens.

## 4. Pareto Method

The Pareto frontier is built once, in the shared function `pareto_frontier`, for table and chart. The statement evaluates the relation Intelligence score/task costs; both sides are equally relevant, and task costs follow the token profile in section 3, not the input price alone. Only rows with comparable benchmark and price evidence are candidates. Since 14.12.2026 (user decision, [CHANGELOG.md](CHANGELOG.md)) there are two groups:

| Group       | Condition                             | Marking                                                | Chart                              |
| ----------- | ------------------------------------- | ------------------------------------------------------ | ---------------------------------- |
| Paid models | Prompt or output price > 0 USD        | `JA`, row green                                        | Line from all frontier points      |
| Free models | Prompt and output price exactly 0 USD | only the highest Intelligence: `JA (Free)`, light blue | Orange single point, no line point |

Reason for the separation: The best free model (task costs 0) previously lay on the shared frontier and displaced paid models (only three points); free models at OpenRouter also change more often than the weekly cycle.

- Axes: X = OpenRouter task costs (shown in the chart as USD × 1000, column `OR Task-Kosten × 1000`), Y = Intelligence Index.
- Control cells in row 4 of the chart sheet (yellow): `C4` = X min, `E4` = X max, `G4` = Y min, `I4` = Y max. The axis follows `E4` upward; the lower bound is `MAX(E4, largest paid Pareto X)`, so that the Pareto line remains fully visible. Smaller `E4` values filter only the remaining model points.
- Pareto points, their labels, and the free single point are always drawn independently of the axis window; the free marker is larger than the main-series markers so that Calc does not cover it with the main series.

## 5. Workbook Structure

The workbook (storage `workbook/`, naming scheme and backups see [README.md](README.md)) contains, among others:

| Sheet                          | Contents                                                                                                                    |
| ------------------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| `Vergleich Marktplätze`        | The one shared table (A–W): AA Intelligence plus OpenRouter input, cache-read, cache-write, output, and task costs; Pareto  |
| ↳                              | column J                                                                                                                    |
| `AA Intelligence vs OR Kosten` | XY chart (Intelligence against task costs × 1000) with Pareto line, free single point, and hidden helper columns; control   |
| ↳                              | cells row 4 (`C4`/`E4`/`G4`/`I4`)                                                                                           |
| `Kostenprofil OpenRouter`      | Empirical task profiles (without/with cache), log source, and the profile guard's required cells                            |
| `Datenquellen`                 | Sources, endpoints, retrieval times, snapshot evidence, and status notes                                                    |
| `LM Studio Status`             | Local inventory status; the refresh does not read inventory files and always marks the local area `not updated`             |
| Further historical sheets      | Older areas such as `whichllm - local Bench`; the refresh preserves them (the local sheet gets the `not updated` note) and  |
| ↳                              | does not recreate them                                                                                                      |

Columns of `Vergleich Marktplätze` (header row 4, excerpt over all 23 columns A–W): Model/Variante, Modellidentität, AA Creator, AA Intelligence, OpenRouter Input $/1M, OpenRouter Output $/1M, OpenRouter Cached Read $/1M, OpenRouter Cached Write $/1M, OpenRouter Kosten/Aufgabe, Pareto (J), AA slug/ID, OpenRouter model ID, OpenRouter canonical slug, OpenRouter display name, OR Short Context, Identity match, Benchmark source, Price source, AA retrieved, OR retrieved, Release, Status, Notes. Value columns carry the prices evidenced by the API; task costs are formula columns referencing `Kostenprofil OpenRouter`. Pareto rows are highlighted in color (paid frontier green, free winner light blue). Chart series use hidden helper columns in the chart sheet because Calc imports series pointing directly at formula cells unreliably.

## 6. Quality, Status, and Gates

Status values of a run: `SUCCESS`, `PARTIAL_SUCCESS`, `NO_UPDATE`, `FAILED` (recorded by the agent workflow in the memory entry; the wrapper record's `status` is only the process exit status). The direct refresh aborts on a live fetch error of either source (see section 1); a completed workbook then needs a separate manual `--offline` start. A row-level gap (missing price, missing benchmark evidence) leaves the affected row blank or `unverified`; it does not abort the refresh. The gate semantics in detail are in the [Policy](skills/monthly-price-benchmark-workbook/references/policy.md).

QA steps after every refresh:

1. Reopen the workbook with openpyxl; check sheet names, cell types, and formulas, scan for error tokens (`#REF!`, `#DIV/0!`, etc.), check ZIP integrity (`testzip()`).
2. Deterministic review with `skills/monthly-price-benchmark-workbook/scripts/review_workbook.py` (`--workbook`, `--report`, optional `--freshness-days`; version 1.2 checks the current AA-Intelligence-only table, required columns, legacy sheets/columns, Pareto values/fills, retrieval freshness, formula errors, and snapshot/inventory markers). The weekly prompt calls it and records verdict and findings in the run report.
3. Visual inspection: View a LibreOffice render of the workbook (chart and table); if that is not possible, state the status `qa_pending` instead of reporting the check as passed.
4. Store reports and run evidence under `review/`; name snapshot hashes and source counts in the report.

Protection mechanisms in `automation/refresh_workbook.py`:

- **Same-day protection:** Target workbook and backup are numbered onward on the same day (`_v2`, `_v3`, …); an existing version is not overwritten.
- **Explicit `--output`:** An explicitly given, already existing `--output` is rejected.
- **Backup:** When the backup path does not exist yet (including the automatically chosen dated path), a byte-identical backup of the source workbook is created. An explicitly passed `--backup` that already exists is left untouched and not verified; the source workbook itself is never modified.

Check tools in the repo:

- `python -m ruff check .`, `python -m ruff format --check .`, `python -m pyright`, `python -m pytest -q`, and `python scripts/check_text_hygiene.py` (required after every run per `automation/monthly-prompt.md` and `AGENTS.md`; the tools are pinned in `requirements-ci.txt` and configured in `pyproject.toml`).
- `python tools/check_manifest_hashes.py` checks the SHA-256 table in the local, non-versioned `PROJECT_MANIFEST.md` when that file exists; in a fresh clone and in CI without the file the check is skipped. With `--staged` the table can be checked against the Git index. A deviating table blocks locally in `pre-commit` and `pre-push` as long as the file is present.
- `python tools/check_monthly_run_status.py` reads `review/monthly-runs/` and `automation/memory.md` and reports in the JSON an `evidence` field (`run_record`, `memory`, or `none`), the weekly fields `expected_run_at`, `expected_week`, `expected_week_start`, `expected_week_end`, `process_status`, `run_status`, `run_id`, and the `verdict` of the calendar week (Monday–Sunday, last due Monday 14:00 local time). Records and memory entries are merged by time so the latest run determines the verdict. A run record counts only with a valid, non-future timestamp at or after the due time; its `status` is the wrapper process status, while the factual run status comes from the memory entry with the same `Lauf-ID` (only a line-anchored `Status:` field counts: `FAILED` → `failed`, `SUCCESS`/`PARTIAL_SUCCESS`/`NO_UPDATE` → `completed`, missing/mismatched status → `unknown`). Memory entries need a documented run date and time (first date token in the heading, not in the future); an entry dated the due Monday requires a time at or after 14:00, otherwise it is unverified and gives `unknown`. An unverified entry or record that could be newer than the latest proven run, and a record and memory entry in the same minute, also give `unknown`.

Hooks and gates in the versioned `.githooks/` (activation: `git config core.hooksPath .githooks` or `pwsh -NoProfile -File scripts/enable-hooks.ps1`; details in [.githooks/README.md](.githooks/README.md)):

- `pre-commit` is the shared template; it blocks whitespace errors, secret patterns, forbidden email domains, user paths and keys in new lines, Ruff findings, and the test gate configured in `.githooks/test-gate.conf` (Ruff format check, Pyright, `scripts/check_text_hygiene.py`, actionlint, pytest -q); the project adapters `.local` add the PowerShell checks through `pre_commit.ps1`, including the blocking manifest hashes.
- `pre-push` blocks Ruff findings, Python syntax errors in `automation/` and `tools/`, and a deviating SHA-256 table. `GITHOOKS_TEST_GATE=0` disables only the shared test gate, `GITHOOKS_LOCAL_GATE=0` only the project-local PowerShell gate.
- GitHub CI under `.github/workflows/` mirrors the rules: `tests.yml` (Ruff check and format, Pyright, manifest hashes, text hygiene, pip-audit, pytest on ubuntu-24.04 and windows-latest), `actionlint.yml`, `hook-regeln.yml`, `permission-guard.yml`, `dependency-review.yml`, and `zizmor.yml`. Text files are pinned to LF without BOM (`.gitattributes`, `.editorconfig`, `scripts/check_text_hygiene.py`). `tools/githooks-test/testrun.sh` contains the hook behavior samples.

## 7. Storage, Versioning, and Archive

Output limits (binding, see `AGENTS.md` and the Policy):

- Refresh runs write exclusively into this project folder: working copies to `workbook/`, snapshots to `data/`, reports and run logs to `review/`, automation memory to `automation/`. The separate local inventory script writes its three files into the folder given by `-ModelsRoot` outside the repository; it is not part of the refresh.
- No publication to the outside; no reading, writing, or changing under `Documents`. Taking over the result is a separate step.
- The Benchmarks project (`external/benchmarks`) is not written to from here; the local checkout is gitignored.

Versioned are configuration, scripts, policy, memory, workbooks, and review reports. Local and gitignored are private data and working folders (`data/`, `backups/`, `external/`) as well as the project files (`MEMORIES.md`, `PLANUNG.md`, `PROJECT_MANIFEST.md`). Gitignored are also regenerable QA artifacts (render, profile, and cache folders under `review/`, `qa/`, `staging/`, `__pycache__/`, etc., and the raw logs `review/monthly-runs/*.log`); the associated status files and reports remain versioned (see `.gitignore` and [README.md](README.md)).

Superseded versions are under `archive/` and in `automation/archive/` (there, the historical Codex scripts with their own README); nothing is deleted there. `automation/memory.md` holds the operating policy and every run entry; `CHANGELOG.md` the changes; `docs/adr/` the durable decisions. The local project files `PLANUNG.md` (planning status), `MEMORIES.md` (session log), and `PROJECT_MANIFEST.md` (evidence) remain gitignored.

## 8. Limits and Known Gaps

- **Local inventory not imported:** `automation/list-models.ps1` writes its files into the folder given by `-ModelsRoot`, but `refresh_workbook.py` does not read them. Every refresh keeps the previous local area and marks it `not updated`. Connecting the inventory to the workbook is an open point.
- **Weekly snapshots:** If a live fetch is not possible for a week, the direct refresh aborts; a separate `--offline` run uses the existing snapshots from `data/` (the report names them). Missing weeks are not reconstructed.
- **No scheduled watchdog:** The external trigger is the Windows task; without a started computer at the scheduled time, no run occurs. The status checker reports this as `missing`.
- **`external/benchmarks` local:** The former submodule checkout is local and gitignored; the repository no longer contains a submodule since 17.12.2026 (ADR 0004). The refresh does not need it.
- **Historical Codex configuration:** `automation/automation.toml` is the former Codex automation configuration. It is not an active part of the weekly run (which today runs under `automation/monthly-prompt.md`, `automation/start_monthly_run.ps1`, and the Windows task), but remains in the repo as evidence. Open point: it shall later provide the list of Pareto models for the Codex configuration (`PLANUNG.md` §10.4, local); for now it stays unchanged.
- **No secrets in artifacts:** All scripts read keys only from environment variables; no keys, tokens, or personal paths in snapshots, reports, workbooks, or logs.

## 9. References and Sources

- [README.md](README.md) – overview, installation, workflow, interfaces.
- [CHANGELOG.md](CHANGELOG.md) – dated change evidence per run.
- Local project files (gitignored, not versioned): `PLANUNG.md` (target picture, decisions, open points), `PROJECT_MANIFEST.md` (structure and SHA-256 evidence), `MEMORIES.md` (session and decision log).
- [automation/memory.md](automation/memory.md) – operating policy and run evidence; [automation/monthly-prompt.md](automation/monthly-prompt.md) is the run's single prompt source.
- [skills/monthly-price-benchmark-workbook/SKILL.md](skills/monthly-price-benchmark-workbook/SKILL.md) with [Policy](skills/monthly-price-benchmark-workbook/references/policy.md) and review script under `scripts/`.
- `docs/` – partly historical holdings, including the original requirements document `docs/Zusammenfassung Monatlicher Preis- und Benchmark-Abgleich.md`, the LM Studio guide, and the billing reference; the current operative short form is in the Policy.
