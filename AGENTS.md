# AGENTS.md – Automatisierter Benchmark-Abgleich

Stand: 06.11.2026

## Zweck und Grenzen

- Kanonischer Projektordner des monatlichen Preis- und Benchmark-Abgleichs; eigenständiges Git-Repository.
- Läufe schreiben ausschließlich in diesen Ordner: Arbeitskopien nach `workbook/`, Snapshots nach `data/`, Berichte nach `review/`, Automationsgedächtnis nach `automation/`.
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
python tools\check_manifest_hashes.py
python tools\check_automation_readiness.py
pwsh -NoProfile -File automation\list-models.ps1
```

## Automation

- Der Monatslauf und sein Wächter liegen unter `~/.codex/automations/monatlicher-preis-und-benchmark-abgleich*`; der verbindliche Skill ist `monthly-price-benchmark-workbook`.
- `automation/automation.toml` ist die aktive Automationskonfiguration; `automation/memory.md` hält die Betriebspolicy.
