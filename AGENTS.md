# AGENTS.md – Automatisierter Benchmark-Abgleich

Stand: 10.12.2026

## Zweck und Grenzen

- Kanonischer Projektordner des monatlichen Preis- und Benchmark-Abgleichs; eigenständiges Git-Repository.
- Läufe schreiben ausschließlich in diesen Ordner: Arbeitskopien nach `workbook/`, Snapshots nach `data/`, Berichte und Laufprotokolle nach `review/`, Automationsgedächtnis nach `automation/`. Überholte Fassungen liegen unter `archive/`; dort wird nichts gelöscht.
- Keine Veröffentlichung nach außen und keine Zugriffe unter `Documents`; die Übergabe ist ein gesonderter, ausdrücklich freizugebender Schritt.
- Das Benchmarks-Projekt wird von hier nicht geschrieben. Die gemeinsame Identitäts- und Inventarlogik kommt als gepinntes Submodul `external/benchmarks`; die Bring-Schuld für den Pointer liegt beim Benchmarks-Projekt.

## Umgebung und Prüfungen

- PowerShell 7+ und Python 3.12; keine bash-Syntax.
- Versionierte Hooks: `git config core.hooksPath .githooks`; der vollständige Ablauf steht in `.githooks/README.md`.
- `pre-commit` blockiert Whitespace-Fehler, Geheimnis-Muster und Ruff-Befunde; eine abweichende SHA-256-Tabelle in `PROJECT_MANIFEST.md` warnt nur.
- `pre-push` blockiert Ruff-Befunde und Python-Syntaxfehler in `automation/` und `tools/`; die SHA-256-Tabelle warnt nur.
- Prüfbefehle:

```powershell
python -m ruff check .
python -m pytest -q
python tools\check_manifest_hashes.py
python tools\check_monthly_run_status.py
pwsh -NoProfile -File automation\list-models.ps1
```

## Automation

- Der Ablauf liegt im Projekt: `/monthly-benchmark` für die OpenCode GUI, `automation/monthly-prompt.md` als einzige Promptquelle und `automation/start_monthly_run.ps1` für den headless-Lauf.
- OpenCode V2 hat keinen eigenen Cron. Die Windows-Aufgabenplanung löst am 1. des Monats um 14:00 Uhr aus; `tools/check_monthly_run_status.py` liest den Nachweis aus `review/monthly-runs/` und `automation/memory.md`.
- Der verbindliche Skill ist `monthly-price-benchmark-workbook`; `automation/memory.md` hält die Betriebspolicy. Die Codex-Automationsdateien unter `~/.codex/automations/` sind historisch und nicht mehr Teil des Ablaufs.
