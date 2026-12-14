# Archiv: historische Automationsdateien der Codex-Zeit

Stand: 14.12.2026

Dieser Ordner enthält überholte, nicht gelöschte Fassungen. Keine Datei hier ist
Bestandteil des monatlichen Laufs; der aktive Ablauf steht unter `automation\` und
`tools\`.

Vorgeschichte: Den Ordner gab es bereits im Oktober 2026 für die Einmal-Artefakte des
Workbook-Refreshs vom 13.10.2026. Dieser Bestand wurde am 03.11.2026 aufgelöst
(Commit `668cd9a`); die Dateien sind nicht mehr vorhanden. Seit 14.12.2026 wird der
Ordner für die historischen Codex-Skripte weiterverwendet.

## Inhalt

| Datei                           | Herkunft                         | Aufgabe in der Codex-Zeit                                                                                                                                                | Ersetzt durch                                                                                                                                     |
| ------------------------------- | -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| `check_monthly_run_status.py`   | `automation\`, eingeführt 03.11. | Las die Codex-State-Datenbanken (`state_5.sqlite`, `thread_history_1.sqlite`) und die Automation-Memory, um den Turn-Status des Monatslaufs als JSON-Verdikt auszugeben. | `tools\check_monthly_run_status.py` (harness-neutral, liest `review\monthly-runs\*.json` und `automation\memory.md`).                             |
| `start_codex_app.ps1`           | `automation\`, eingeführt 03.11. | Startete die Codex-Desktop-App für die Windows-Anmeldeaufgabe; ermittelte `codex.exe` dynamisch und protokollierte nach `%LOCALAPPDATA%`.                                | Windows-Aufgabenplanung startet `automation\start_monthly_run.ps1`; eine App muss dafür nicht laufen.                                             |
| `check_automation_readiness.py` | `tools\`, eingeführt 03.11.      | Read-only-Betriebsbereitschaftsprüfung der Codex-Automation (Konfiguration, Zielprojekt, Modell, Submodul, Skill, Memory, Manifest, Anmeldeaufgabe).                     | Keine Nachfolgedatei; die Prüfungen sind auf `tools\check_monthly_run_status.py`, `tools\check_manifest_hashes.py` und die pytest-Tests verteilt. |

Die drei Dateien sind historisch, weil der Monatslauf am 10.12.2026 auf OpenCode
umgestellt wurde (`automation\start_monthly_run.ps1`, `automation\monthly-prompt.md`,
`.opencode\commands\monthly-benchmark.md`). Die Codex-Automationen unter
`~\.codex\automations\` sind nicht mehr Teil des Ablaufs.

## Hinweise zum Lesen

- `check_automation_readiness.py` liegt jetzt zwei Ebenen unter der Projektwurzel;
  `ROOT` wurde auf `parents[2]` angepasst. Das Skript würde beim Ausführen weiterhin
  die nicht mehr vorhandene Codex-Automation prüfen und deshalb Befunde melden;
  es dient nur der Nachvollziehbarkeit.
- `check_monthly_run_status.py` liest ausschließlich `~\.codex`; ohne diese Datenbanken
  bricht es mit einem Prüffehler ab. Der aktive Statusprüfer steht in `tools\`.
- `start_codex_app.ps1` startet die Codex-App und wird nicht mehr ausgelöst.

Die SHA-256-Werte der drei Dateien stehen in der Tabelle `Prüfnachweis` des
`PROJECT_MANIFEST.md`.
