# Automated Benchmark Comparison

Deutsch: [README_de.md](README_de.md)

This project runs a weekly price and benchmark comparison for language models at OpenRouter (scheduled on Mondays at 14:00 local time) and determines the Pareto winners. It joins the weighted prices (task prices) from the OpenRouter catalog with the Intelligence Index from Artificial Analysis in one workbook with Pareto highlighting. The result is a new dated working copy of the xlsx workbook, snapshots of the sources, and a review report – exclusively inside this project folder, with no publication to the outside.

The technical and methodological rules are in [METHODOLOGY.md](METHODOLOGY.md). This README gives the overview for getting started, installation, and operation.

## Function

- Purpose: Every week (Mondays 14:00 local time), show which OpenRouter models have the best price-performance relation (Pareto frontier) per task.
- Sources: OpenRouter catalog and usage data, Artificial Analysis (Free API), plus a local LM Studio inventory produced by a separate script (not read by the refresh; the local workbook area remains unchanged with `not updated`).
- Core benefit: One shared table `Vergleich Marktplätze` with Intelligence score plus input, cache, output, and task costs per model, supplemented by an XY chart with a visible Pareto line and marked Pareto models.

## Result

- Workbook in `workbook/` with the naming scheme `Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_<YYYYMMDD>_v<N>.xlsx` and, if the backup path is free, a byte-identical backup of the previous version (`.backup_<YYYYMMDD>[_v<N>].xlsx`; an existing explicit `--backup` is left untouched and not verified). The source workbook is never overwritten; a second run on the same day continues numbering with `_v2`, `_v3`, …
- Sheet `Vergleich Marktplätze`: all AA models with an Intelligence value, plus exact OpenRouter prices; Pareto column J (`JA` for paid, `JA (Free)` for the best free model).
- Sheet `AA Intelligence vs OR Kosten`: XY chart (X = task costs, Y = Intelligence) with Pareto line and an orange single point for the best free model.
- Snapshots of the sources under `data/` (local, gitignored), review and run reports under `review/` (run records under `review/monthly-runs/`).
- No publication to the outside and no access under `Documents`; taking over the result is a separate step that requires explicit approval.

## Structure

| Path                                       | Contents                                                                                       | Versioning     |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------- | -------------- |
| `automation/`                              | Weekly run: `refresh_workbook.py`, `monthly-prompt.md`, `memory.md`, PowerShell scripts        | versioned      |
| `automation/archive/`                      | Historical Codex scripts with an explanatory README; not part of the weekly run                | versioned      |
| `analysis/`                                | Reproducible token/cost profiles from OpenRouter activity and Explorer exports                 | versioned      |
| `data/`                                    | Local snapshots (Artificial Analysis, OpenRouter) and export CSVs (private)                    | local,         |
| ↳                                          |                                                                                                | gitignored     |
| `docs/`                                    | Summaries, LM Studio guide, and `docs/adr/` (architecture decisions)                           | versioned      |
| `review/`                                  | Review reports, QA evidence, and run records (`review/monthly-runs/`)                          | versioned*     |
| `workbook/`                                | Working copies and dated versions of the workbook, backups                                     | versioned*     |
| `backups/`                                 | Local backups and history bundles before cleanups                                              | local,         |
| ↳                                          |                                                                                                | gitignored     |
| `archive/`                                 | Superseded workbook versions; nothing is deleted there                                         | versioned*     |
| `external/benchmarks`                      | Local checkout of the Benchmarks project, no longer a submodule (see note below)               | local,         |
| ↳                                          |                                                                                                | gitignored     |
| `skills/monthly-price-benchmark-workbook/` | Binding project skill with policy and review script                                            | versioned      |
| `tests/`                                   | pytest tests (`test_*.py`; `conftest.py` places `tmp_path` under `tests/artifacts/`)           | versioned      |
| `tools/`                                   | `check_manifest_hashes.py`, `check_monthly_run_status.py`, `githooks-test/` (hook regression   | versioned      |
| ↳                                          | test)                                                                                          |                |
| `.github/`                                 | GitHub workflows (`tests`, `actionlint`, `hook-regeln`, `permission-guard`,                    | versioned      |
| ↳                                          | `dependency-review`, `zizmor`) and `CODEOWNERS`                                                |                |
| `.githooks/`                               | Versioned Git hooks (`pre-commit`, `pre-push`, `commit-msg`, local adapters, `test-gate.conf`) | versioned      |
| `.opencode/`                               | GUI command `/monthly-benchmark`                                                               | versioned      |
| `opencode.jsonc`                           | Registers the local skills (`./skills`)                                                        | versioned      |
| `scripts/`                                 | `check_text_hygiene.py` (LF and no-BOM proof for tracked text files), `enable-hooks.ps1` (sets | versioned      |
| ↳                                          | `core.hooksPath`)                                                                              |                |
| `requirements-ci.txt`                      | Pinned test and CI tools: `ruff`, `pytest`, `pyright`, `pip-audit`, `openpyxl`                 | versioned      |
| `pyproject.toml`                           | Configuration for Ruff, pytest, and Pyright (no runtime dependencies declared)                 | versioned      |
| `PLANUNG.md`                               | Status, corrections to the target picture, and open points (local)                             | local,         |
| ↳                                          |                                                                                                | gitignored     |
| `CHANGELOG.md`                             | Change log in Keep-a-Changelog style                                                           | versioned      |
| `MEMORIES.md`                              | Status and decision log of the work sessions (local)                                           | local,         |
| ↳                                          |                                                                                                | gitignored     |
| `PROJECT_MANIFEST.md`                      | Purpose, structure, SHA-256 evidence, and project status (local)                               | local,         |
| ↳                                          |                                                                                                | gitignored     |
| `METHODOLOGY.md`, `METHODOLOGY_de.md`      | Technical-methodological system in English and German (matching, costs, Pareto, gates)         | versioned      |

\* Gitignored are private and local working folders (`data/`, `backups/`, `external/`), the local project files (`MEMORIES.md`, `PLANUNG.md`, `PROJECT_MANIFEST.md`) as well as regenerable artifacts (`.gitignore`): QA render and profile folders under `review/` (`review/render_*/`, `review/lo_*/`, `review/uno_*/`, `review/recalc_*/`, `review/qa/`), `qa/`, caches (`__pycache__/`, `.pytest_cache/`, `.ruff_cache/`), `staging/`, `tests/artifacts/` (pytest `tmp_path`), and the raw logs `review/monthly-runs/*.log`. The associated status files (`*.json`) and reports (`*.md`) remain versioned.

### Note on `external/benchmarks`

The Benchmarks project lives locally under `external/benchmarks` and is no longer included as a Git submodule (the binding was removed on 17.12.2026 before publication); the folder is gitignored and not part of the repository. The active identity and matching logic lives in `automation/refresh_workbook.py` (its own functions `model_identity_key`, `aa_identity`, `or_identity`, …); no active script imports the local checkout, so the refresh does not need it. Taking over the former submodule logic was explicitly rejected on 11.12.2026 (see [CHANGELOG.md](CHANGELOG.md) and the local project file `PLANUNG.md` §8, not versioned). The Benchmarks project is not written to from here.

## Workflow

Triggers:

1. **Windows Task Scheduler** (weekly on Mondays, 14:00 local time; task name unchanged: `Monatlicher Benchmark-Abgleich (OpenCode)`) starts `automation/start_monthly_run.ps1`. OpenCode V2 has no cron of its own.
2. **GUI command** `/monthly-benchmark` in OpenCode (agent `general`).
3. **Manual run** directly via `automation/refresh_workbook.py`.

Procedure (all three paths use the same scripts and rules):

1. Preparation: Read `AGENTS.md`, `automation/memory.md`, and the skill `monthly-price-benchmark-workbook`; the [Policy](skills/monthly-price-benchmark-workbook/references/policy.md) and [METHODOLOGY.md](METHODOLOGY.md) are the rule sources. Use `python automation/refresh_workbook.py --dry-run` to check the source workbook, target workbook, and backup (the source workbook is never overwritten).
2. Local inventory (separate manual step, not part of the unattended weekly run): `pwsh -NoProfile -File automation/list-models.ps1 -ModelsRoot <models-folder>` writes `gguf-liste.txt`, `model-list.json`, and `artificial-analysis-models.json` into that folder (the script default is a machine-specific model directory outside the repository; set it explicitly). `automation/monthly-prompt.md` does not call it because its outputs are written outside the project folder. Name the source (`lms`, `api`, or `derived-from-filesystem`) in the inventory report. `refresh_workbook.py` does not read these files: it keeps the previous local area and always marks it `not updated`.
3. Refresh: `python automation/refresh_workbook.py --run-date <YYYY-MM-DD>` creates the new workbook and, if the backup path does not exist yet, a byte-identical backup. With new Explorer CSVs, run `analysis/openrouter_explorer_profile.py` first. Without live sources: `--offline` with local snapshots from `data/`. A live fetch error aborts the direct refresh with an exception; a completed workbook then needs a separate manual run with `--offline` against existing snapshots.
4. Review: Reopen the workbook (openpyxl), check error tokens and ZIP integrity, visual inspection in LibreOffice; report to `review/`.
5. Completion: Add a run entry with status to `automation/memory.md`, update the local `PROJECT_MANIFEST.md` if evidence changed (when present; not versioned), run the check commands from [Installation and Setup](#installation-and-setup) (Ruff check and format, Pyright, pytest, text hygiene, manifest hashes locally only).

Run status values: `SUCCESS`, `PARTIAL_SUCCESS`, `NO_UPDATE`, `FAILED`. The status checker `python tools/check_monthly_run_status.py` reads the run records in `review/monthly-runs/` and the memory entries in `automation/memory.md` and outputs a JSON verdict (`verdict`, `evidence`, `reason`) for the current calendar week (Monday–Sunday) and the last due Monday 14:00 local time. Records and memory entries are compared by time, so the latest run wins. A run record needs a valid, non-future timestamp at or after that due time; its `status` is the wrapper process status, and the factual run status comes from the memory entry with the same `Lauf-ID` (only a line-anchored `Status:` field counts; `FAILED` gives `failed`, `SUCCESS`/`PARTIAL_SUCCESS`/`NO_UPDATE` give `completed`, a missing or mismatched status gives `unknown`). Memory entries need a documented run date and time (read from the first date token in the heading; not in the future); an entry dated the due Monday needs a time at or after 14:00, otherwise it is unverified and gives `unknown`. An unverified entry or record that could be newer than the latest proven run, and a record and memory entry in the same minute, also give `unknown`.

The headless path writes, via `automation/start_monthly_run.ps1`, a record `review/monthly-runs/<YYYY-MM-DD>.json` (versioned) and a raw log `<YYYY-MM-DD>.log` (gitignored). The record's `status` is the wrapper process status (`status_scope=process_exit`), the record carries the `run_id` (`Lauf-ID`), and the factual run status belongs in the memory entry with the same `Lauf-ID`. The single prompt source is `automation/monthly-prompt.md`; the script sets the model and log path.

## Interfaces

### CLI: `automation/refresh_workbook.py`

| Option            | Description                                                                                                                              |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `--root ROOT`     | Repository root (default: folder above `automation/`)                                                                                    |
| `--workbook PATH` | Source workbook (never overwritten)                                                                                                      |
| `--output PATH`   | New dated target workbook; must not exist yet (an existing `--output` is rejected)                                                       |
| `--backup PATH`   | Optional backup path; copies the source workbook only if the path does not exist yet (an existing explicit file is left untouched and    |
| ↳                 | not verified as a backup)                                                                                                                |
| `--data-dir PATH` | Snapshot directory (default: `data/`)                                                                                                    |
| `--report PATH`   | JSON report of the cost profile                                                                                                          |
| `--run-date DATE` | Run date as `YYYY-MM-DD`                                                                                                                 |
| `--offline`       | Use local snapshots from `--data-dir`; no HTTP requests                                                                                  |
| `--dry-run`       | Only check paths and print the plan; write nothing                                                                                       |

### Other scripts and tools

| Script / tool                                                        | Purpose and parameters                                                                |
| -------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `analysis/openrouter_explorer_profile.py`                            | Token/cost profile from the Explorer CSVs; `--fetch-requests` loads request counts    |
| ↳                                                                    | from the OpenRouter Analytics API (help: `--help`)                                    |
| `analysis/openrouter_token_profile.py`                               | Token profile from the OpenRouter activity log (empirical basis)                      |
| `skills/monthly-price-benchmark-workbook/scripts/review_workbook.py` | Workbook conformance review; does not modify the workbook, writes the JSON report and |
| ↳                                                                    | creates its parent folder:                                                            |
| ↳                                                                    | `--workbook <path> --report <report.json> [--freshness-days N]`                       |
| `tools/check_monthly_run_status.py`                                  | JSON run evidence for the current week (Monday–Sunday, last due Monday 14:00 local    |
| ↳                                                                    | time) from `review/monthly-runs/` and `automation/memory.md`                          |
| `tools/check_manifest_hashes.py`                                     | Check the SHA-256 table in the local `PROJECT_MANIFEST.md` (only when present;        |
| ↳                                                                    | `--update` updates the hashes)                                                        |
| `automation/start_monthly_run.ps1`                                   | Headless run via `opencode run --agent general --auto`; accepts `-RunDate`, `-Model`, |
| ↳                                                                    | `-CatchUp`                                                                            |
| `automation/register_monthly_task.ps1`                               | Sets up or updates the Windows task (weekly on Mondays, 14:00 local time; existing    |
| ↳                                                                    | task name kept); `-Remove` removes it; starts no run                                  |
| `automation/list-models.ps1`                                         | Separate local LM Studio inventory; writes `gguf-liste.txt`, `model-list.json`, and   |
| ↳                                                                    | `artificial-analysis-models.json` into `-ModelsRoot` (default: a machine-specific     |
| ↳                                                                    | external model directory; set explicitly); `-SkipArtificialAnalysis` skips the AA     |
| ↳                                                                    | fetch; not read by the refresh                                                        |
| `automation/set_openrouter_management_key.ps1`                       | Sets `OPENROUTER_MANAGEMENT_KEY` in the user environment and checks the permission    |
| `automation/start_llmster_daemon.ps1`                                | Starts the LM Studio daemon (llmster) in the newest installed version                 |

### Environment variables (names only, no values)

| Variable                      | Used by                                                                                                                      |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `ARTIFICIAL_ANALYSIS_API_KEY` | Artificial Analysis fetch in `refresh_workbook.py` and `list-models.ps1`                                                     |
| `OPENROUTER_API_KEY`          | OpenRouter catalog fetch in `refresh_workbook.py`                                                                            |
| `OPENROUTER_MANAGEMENT_KEY`   | Only `analysis/openrouter_explorer_profile.py --fetch-requests` and `set_openrouter_management_key.ps1`; not required for    |
| ↳                             | the workbook refresh                                                                                                         |
| `LM_API_TOKEN`                | Local LM Studio API in `list-models.ps1` (optional)                                                                          |
| `MONTHLY_RUN_MODEL`           | Model override for `automation/start_monthly_run.ps1`                                                                        |

### External APIs and data sources

| Source                          | Endpoint / reference                                                                                       |
| ------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| Artificial Analysis (Free Tier) | `https://artificialanalysis.ai/api/v2/language/models/free` (all pages, Intelligence Index only)           |
| OpenRouter catalog              | `https://openrouter.ai/api/v1/models?max_price=2` (without `category`/`zdr`)                               |
| OpenRouter Analytics (optional) | `POST https://openrouter.ai/api/v1/analytics/query` (metric `request_count`); only with `--fetch-requests` |
| Local LM Studio inventory       | `automation/list-models.ps1`; outputs in `-ModelsRoot` (separate; not read by the refresh)                 |
| OpenCode (GUI and headless)     | Command `/monthly-benchmark` or `opencode run --agent general`                                             |
| Windows Task Scheduler          | External trigger (weekly on Mondays, 14:00 local time); OpenCode V2 has no cron                            |

The JSON output of `tools/check_monthly_run_status.py` contains `checked_at`, `expected_run_at`, `expected_week`, `expected_week_start`, `expected_week_end`, `memory`, `evidence` (`run_record`, `memory`, or `none`), `verdict` (`completed`, `failed`, `running`, `stalled`, `missing`, `unknown`), `reason`, `process_status` (wrapper record), `run_status` (documented factual status), `run_records`, and `premature_records`/`unverified_records` when present. Details on sources, matching, costs, and Pareto are in [METHODOLOGY.md](METHODOLOGY.md).

## Installation and Setup

Prerequisites:

- Windows with PowerShell 7+ and Python 3.12; the Git hooks are POSIX sh for Git Bash.
- Git and the versioned hooks: `git config core.hooksPath .githooks` or `pwsh -NoProfile -File scripts\enable-hooks.ps1`. A local checkout under `external/benchmarks` is optional; the refresh does not need it (see the note below).
- Python packages: `openpyxl` (imported by `automation/refresh_workbook.py`) and the pinned tools from `requirements-ci.txt` (`ruff==0.17.5`, `pytest==9.2.0`, `pyright==1.1.414`, `pip-audit==2.10.1`, `openpyxl==3.1.5`), for example installed with `python -m pip install -r requirements-ci.txt`. `pyproject.toml` holds the Ruff, pytest, and Pyright configuration and pins the Ruff version; the repo declares no runtime dependencies there.
- OpenCode CLI for GUI and headless runs. The headless run uses agent `general`; the default model in `automation/start_monthly_run.ps1` is `opencode/gpt-6-luna` and can be overridden via `MONTHLY_RUN_MODEL`.
- Optional: LibreOffice for visually inspecting the workbook; optional LM Studio / llmster for the separate local inventory (writes into `-ModelsRoot`, outside the repository).

Minimal steps to the first dry run:

```powershell
git clone <REPO-URL>
Set-Location <repo>
git config core.hooksPath .githooks
python automation/refresh_workbook.py --dry-run
```

The dry run only resolves the paths and prints the plan (source workbook, target workbook, backup); it writes nothing and does not load snapshots, even with `--offline`. The repository contains no submodule; a local checkout under `external/benchmarks` is optional. `data/` and `backups/` are local and gitignored; a fresh clone creates snapshots itself during a live run.

Checks and gates: The versioned hooks under `.githooks/` and the GitHub workflows under `.github/workflows/` enforce the same rules. `pre-commit` blocks whitespace errors, secret patterns, forbidden email domains, user paths and keys in new lines, Ruff findings, and the test gate (Ruff format check, Pyright, text hygiene, actionlint, pytest); `pre-push` blocks Ruff findings, Python syntax errors, and a deviating SHA-256 table. Text files must use LF without BOM. Details are in [.githooks/README.md](.githooks/README.md) and `tools/githooks-test/README.md`.

Set up or update the Windows task (run by the user; starts no run; the task name remains `Monatlicher Benchmark-Abgleich (OpenCode)`, so re-running overwrites the existing task with the weekly trigger on Mondays 14:00 local time):

```powershell
pwsh -NoProfile -File automation/register_monthly_task.ps1
# Remove: pwsh -NoProfile -File automation/register_monthly_task.ps1 -Remove
```

Keys are provided exclusively via environment variables (see table above); never write values to files, logs, or reports.

Check commands:

```powershell
python -m ruff check .
python -m ruff format --check .
python -m pyright
python -m pytest -q
python scripts\check_text_hygiene.py
python tools\check_manifest_hashes.py
python tools\check_monthly_run_status.py
pwsh -NoProfile -File automation/list-models.ps1 -ModelsRoot <models-folder>
```

`actionlint` (installed separately; also part of the test gate) and `bash tools/githooks-test/testrun.sh` (hook behavior samples; needs Git Bash and gitleaks) complement the list. The manifest check runs locally only when the non-versioned `PROJECT_MANIFEST.md` exists; in a fresh clone it is skipped.

## Further Documentation

- [METHODOLOGY.md](METHODOLOGY.md) – data sources, identity and matching, cost calculation, Pareto method, workbook structure, gates.
- [CHANGELOG.md](CHANGELOG.md) – the project's change log.
- [skills/monthly-price-benchmark-workbook/](skills/monthly-price-benchmark-workbook/SKILL.md) – binding skill with [Policy](skills/monthly-price-benchmark-workbook/references/policy.md).
- Local project files (gitignored, not versioned): `PLANUNG.md`, `MEMORIES.md`, `PROJECT_MANIFEST.md`.
- `docs/adr/` contains accepted architecture decisions: weekly Monday schedule (`0001`), shared hook/CI test baseline (`0002`), gitleaks without ignore exceptions plus history cleanup (`0003`), GitHub publication with cleanup and submodule removal (`0004`), and local project files outside the repository (`0005`).
- `docs/` contains the original requirements document (`docs/Zusammenfassung Monatlicher Preis- und Benchmark-Abgleich.md`), the LM Studio guide, and further documents; they are partly historical and serve as provenance.
