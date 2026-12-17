# AGENTS.md – Automatisierter Benchmark-Abgleich

Stand: 17.12.2026

## Zweck und Grenzen

- Kanonischer Projektordner des wöchentlichen Preis- und Benchmark-Abgleichs; eigenständiges Git-Repository.
- Läufe schreiben ausschließlich in diesen Ordner: Arbeitskopien nach `workbook/`, Snapshots nach `data/`, Berichte und Laufprotokolle nach `review/`, Automationsgedächtnis nach `automation/`. Überholte Fassungen liegen unter `archive/`; dort wird nichts gelöscht. `data/`, `backups/` und `external/` sind lokal und gitignored (private Daten bzw. lokaler Checkout).
- Keine Veröffentlichung nach außen und keine Zugriffe unter `Documents`; die Übergabe ist ein gesonderter, ausdrücklich freizugebender Schritt.
- Das Benchmarks-Projekt wird von hier nicht geschrieben. `external/benchmarks` ist ein lokaler, nicht versionierter Checkout ohne aktive Nutzung (kein Submodul mehr); die aktive Identitäts- und Matching-Logik liegt in `automation/refresh_workbook.py`.
- Lokale Projektakten `MEMORIES.md`, `PLANUNG.md` und `PROJECT_MANIFEST.md` sind gitignored und nicht Teil des veröffentlichten Repositories; sie bleiben im Arbeitsordner erhalten.

## Umgebung und Prüfungen

- PowerShell 7+ und Python 3.12; die Git-Hooks sind POSIX-sh für Git-Bash.
- Versionierte Hooks: `git config core.hooksPath .githooks` oder `pwsh -NoProfile -File scripts\enable-hooks.ps1`; der vollständige Ablauf steht in `.githooks/README.md`.
- `pre-commit` blockiert Whitespace-Fehler, Geheimnis-Muster in den gestagten Git-Index-Blobs, verbotene E-Mail-Domains, Benutzerpfade/Schlüssel in neuen Zeilen, Ruff-Befunde und das Test-Gate (Ruff-Format, Pyright, Text-Hygiene, actionlint, pytest); eine abweichende SHA-256-Tabelle in der lokalen `PROJECT_MANIFEST.md` blockiert, solange die Datei vorhanden ist. gitleaks läuft ohne Ausnahmenliste.
- Architekturentscheidungen stehen unter `docs/adr/`; die Prüf-Baseline ist in `docs/adr/0002-gemeinsame-pruef-baseline-hooks-und-ci.md` festgehalten.
- `pre-push` blockiert Ruff-Befunde, Python-Syntaxfehler und - bei vorhandener lokaler `PROJECT_MANIFEST.md` - eine abweichende SHA-256-Tabelle.
- GitHub-CI: `.github/workflows/tests.yml`, `actionlint.yml`, `hook-regeln.yml`, `permission-guard.yml`, `dependency-review.yml`, `zizmor.yml`; Werkzeug-Pins in `requirements-ci.txt`, Konfiguration in `pyproject.toml`.
- Prüfbefehle:

```powershell
python -m ruff check .
python -m ruff format --check .
python -m pyright
python -m pytest -q
python scripts\check_text_hygiene.py
python tools\check_manifest_hashes.py
python tools\check_monthly_run_status.py
pwsh -NoProfile -File automation\list-models.ps1 -ModelsRoot <models-folder>
```

## Automation

- Der Ablauf liegt im Projekt: `/monthly-benchmark` für die OpenCode GUI, `automation/monthly-prompt.md` als einzige Promptquelle und `automation/start_monthly_run.ps1` für den headless-Lauf.
- OpenCode V2 hat keinen eigenen Cron. Die Windows-Aufgabenplanung löst wöchentlich montags um 14:00 Uhr aus (Aufgabenname unverändert `Monatlicher Benchmark-Abgleich (OpenCode)`); nach Skriptänderungen mit `pwsh -NoProfile -File automation\register_monthly_task.ps1` neu registrieren. `tools/check_monthly_run_status.py` liest den Nachweis aus `review/monthly-runs/` und `automation/memory.md`.
- Der verbindliche Skill ist `monthly-price-benchmark-workbook`; `automation/memory.md` hält die Betriebspolicy. Die Codex-Automationsdateien unter `~/.codex/automations/` und `automation/automation.toml` sind historisch und nicht mehr Teil des Ablaufs.
