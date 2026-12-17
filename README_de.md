# Automatisierter Benchmark-Abgleich

English: [README.md](README.md)

Dieses Projekt führt wöchentlich (montags 14:00 Uhr Ortszeit) einen Preis- und Benchmark-Abgleich für Sprachmodelle bei OpenRouter durch und ermittelt die Pareto-Sieger. Es verbindet die gewichteten Preise (Task-Preise) aus dem OpenRouter-Katalog mit dem Intelligence Index von Artificial Analysis zu einer Arbeitsmappe mit Pareto-Hervorhebung. Ergebnis sind eine neue datierte Arbeitskopie der xlsx-Arbeitsmappe, Snapshots der Quellen und ein Prüfbericht – ausschließlich innerhalb dieses Projektordners, ohne Veröffentlichung nach außen.

Die fachlich-methodischen Regeln stehen in [METHODOLOGY_de.md](METHODOLOGY_de.md). Dieses README gibt den Überblick für Einstieg, Installation und Betrieb.

## Funktion

- Zweck: Wöchentlich (montags 14:00 Uhr Ortszeit) zeigen, welche OpenRouter-Modelle pro Aufgabe die beste Preis-Leistungs-Relation (Pareto-Frontier) haben.
- Quellen: OpenRouter-Katalog und -Nutzungsdaten, Artificial Analysis (Free API), dazu eine lokale LM-Studio-Inventur aus einem getrennten Skript (nicht vom Refresh gelesen; der lokale Workbook-Bereich bleibt mit `not updated` unverändert).
- Kernnutzen: Eine gemeinsame Tabelle `Vergleich Marktplätze` mit Intelligence-Score plus Input-, Cache-, Output- und Task-Kosten je Modell, ergänzt um ein XY-Diagramm sichtbarer Pareto-Linie und markierten Pareto-Modellen.

## Ergebnis

- Arbeitsmappe in `workbook/` mit Namensschema `Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_<JJJJMMTT>_v<N>.xlsx` und, sofern der Backup-Pfad noch frei ist, bytegleichem Backup der Vorfassung (`.backup_<JJJJMMTT>[_v<N>].xlsx`; ein bereits vorhandenes explizites `--backup` wird weder überschrieben noch als Sicherung geprüft). Die Quellmappe wird nie überschrieben; ein zweiter Lauf am selben Tag nummeriert mit `_v2`, `_v3`, … weiter.
- Blatt `Vergleich Marktplätze`: alle AA-Modelle mit Intelligence-Wert, dazu exakte OpenRouter-Preise; Pareto-Spalte J (`JA` bezahlt, `JA (Free)` für das beste kostenlose Modell).
- Blatt `AA Intelligence vs OR Kosten`: XY-Diagramm (X = Task-Kosten, Y = Intelligence) mit Pareto-Linie und orangefarbenem Einzelpunkt für das beste Free-Modell.
- Snapshots der Quellen unter `data/` (lokal, gitignored), Prüf- und Laufberichte unter `review/` (Laufdatensätze unter `review/monthly-runs/`).
- Keine Veröffentlichung nach außen und keine Zugriffe unter `Documents`; die Übernahme des Ergebnisses ist ein gesonderter, ausdrücklich freizugebender Schritt.

## Struktur

| Pfad                                       | Inhalt                                                                                       | Versionierung    |
| ------------------------------------------ | -------------------------------------------------------------------------------------------- | ---------------- |
| `automation/`                              | Wochenlauf: `refresh_workbook.py`, `monthly-prompt.md`, `memory.md`, PowerShell-Skripte      | versioniert      |
| `automation/archive/`                      | Historische Codex-Skripte mit erklärendem README; kein Teil des Wochenlaufs                  | versioniert      |
| `analysis/`                                | Reproduzierbare Token-/Kostenprofile aus OpenRouter-Aktivitäts- und Explorer-Exporten        | versioniert      |
| `data/`                                    | Lokale Snapshots (Artificial Analysis, OpenRouter) und Export-CSVs (privat)                  | lokal,           |
| ↳                                          |                                                                                              | gitignored       |
| `docs/`                                    | Zusammenfassungen, LM-Studio-Anleitung und `docs/adr/` (Architekturentscheidungen)           | versioniert      |
| `review/`                                  | Prüfberichte, QA-Nachweise und Laufdatensätze (`review/monthly-runs/`)                       | versioniert*     |
| `workbook/`                                | Arbeitskopien und datierte Fassungen der Arbeitsmappe, Backups                               | versioniert*     |
| `backups/`                                 | Lokale Sicherungen und Historie-Bundles vor Bereinigungen                                    | lokal,           |
| ↳                                          |                                                                                              | gitignored       |
| `archive/`                                 | Überholte Workbook-Fassungen; dort wird nichts gelöscht                                      | versioniert*     |
| `external/benchmarks`                      | Lokaler Checkout des Benchmarks-Projekts, kein Submodul mehr (siehe Hinweis unten)           | lokal,           |
| ↳                                          |                                                                                              | gitignored       |
| `skills/monthly-price-benchmark-workbook/` | Verbindlicher Projekt-Skill mit Policy und Review-Skript                                     | versioniert      |
| `tests/`                                   | pytest-Tests (`test_*.py`; `conftest.py` legt `tmp_path` unter `tests/artifacts/` an)        | versioniert      |
| `tools/`                                   | `check_manifest_hashes.py`, `check_monthly_run_status.py`, `githooks-test/`                  | versioniert      |
| ↳                                          | (Hook-Regressionstest)                                                                       |                  |
| `.github/`                                 | GitHub-Workflows (`tests`, `actionlint`, `hook-regeln`, `permission-guard`,                  | versioniert      |
| ↳                                          | `dependency-review`, `zizmor`) und `CODEOWNERS`                                              |                  |
| `.githooks/`                               | Versionierte Git-Hooks (`pre-commit`, `pre-push`, `commit-msg`, lokale Adapter,              | versioniert      |
| ↳                                          | `test-gate.conf`)                                                                            |                  |
| `.opencode/`                               | GUI-Kommando `/monthly-benchmark`                                                            | versioniert      |
| `opencode.jsonc`                           | Registriert die lokalen Skills (`./skills`)                                                  | versioniert      |
| `scripts/`                                 | `check_text_hygiene.py` (LF- und BOM-Nachweis für versionierte Textdateien),                 | versioniert      |
| ↳                                          | `enable-hooks.ps1` (setzt `core.hooksPath`)                                                  |                  |
| `requirements-ci.txt`                      | Gepinnte Test- und CI-Werkzeuge: `ruff`, `pytest`, `pyright`, `pip-audit`, `openpyxl`        | versioniert      |
| `pyproject.toml`                           | Konfiguration für Ruff, pytest und Pyright (keine Laufzeitabhängigkeiten deklariert)         | versioniert      |
| `PLANUNG.md`                               | Stand, Korrekturen zum Zielbild und offene Punkte (lokal)                                    | lokal,           |
| ↳                                          |                                                                                              | gitignored       |
| `CHANGELOG.md`                             | Änderungsnachweis im Keep-a-Changelog-Stil                                                   | versioniert      |
| `MEMORIES.md`                              | Zustands- und Entscheidungsprotokoll der Arbeitssitzungen (lokal)                            | lokal,           |
| ↳                                          |                                                                                              | gitignored       |
| `PROJECT_MANIFEST.md`                      | Zweck, Struktur, SHA-256-Prüfnachweis und Projektstatus (lokal)                              | lokal,           |
| ↳                                          |                                                                                              | gitignored       |
| `METHODOLOGY.md`, `METHODOLOGY_de.md`      | Fachlich-methodische Systematik auf Englisch und Deutsch (Matching, Kosten, Pareto, Gates)   | versioniert      |

\* Gitignored sind private und lokale Arbeitsordner (`data/`, `backups/`, `external/`), die lokalen Projektakten (`MEMORIES.md`, `PLANUNG.md`, `PROJECT_MANIFEST.md`) sowie regenerierbare Artefakte (`.gitignore`): QA-Render- und Profilordner unter `review/` (`review/render_*/`, `review/lo_*/`, `review/uno_*/`, `review/recalc_*/`, `review/qa/`), `qa/`, Caches (`__pycache__/`, `.pytest_cache/`, `.ruff_cache/`), `staging/`, `tests/artifacts/` (pytest `tmp_path`) sowie die Rohprotokolle `review/monthly-runs/*.log`. Die zugehörigen Statusdateien (`*.json`) und Berichte (`*.md`) bleiben versioniert.

### Hinweis zu `external/benchmarks`

Das Benchmarks-Projekt liegt lokal unter `external/benchmarks` und ist nicht mehr als Git-Submodul eingebunden (die Einbindung wurde am 17.12.2026 vor der Veröffentlichung entfernt); der Ordner ist gitignored und nicht Teil des Repositories. Die aktive Identitäts- und Matching-Logik liegt in `automation/refresh_workbook.py` (eigene Funktionen `model_identity_key`, `aa_identity`, `or_identity` …); kein aktives Skript importiert den lokalen Checkout, der Refresh braucht ihn nicht. Die Übernahme der früheren Submodul-Logik wurde am 11.12.2026 ausdrücklich verworfen (siehe [CHANGELOG.md](CHANGELOG.md) und die lokale Projektakte `PLANUNG.md` §8, nicht versioniert). Das Benchmarks-Projekt wird von hier nicht geschrieben.

## Workflow

Auslöser:

1. **Windows-Aufgabenplanung** (wöchentlich montags, 14:00 Uhr Ortszeit; Aufgabenname unverändert: `Monatlicher Benchmark-Abgleich (OpenCode)`) startet `automation/start_monthly_run.ps1`. OpenCode V2 hat keinen eigenen Cron.
2. **GUI-Kommando** `/monthly-benchmark` in OpenCode (Agent `general`).
3. **Manueller Lauf** direkt über `automation/refresh_workbook.py`.

Ablauf (alle drei Wege nutzen dieselben Skripte und Regeln):

1. Vorbereitung: `AGENTS.md`, `automation/memory.md` und den Skill `monthly-price-benchmark-workbook` lesen; [Policy](skills/monthly-price-benchmark-workbook/references/policy.md) und [METHODOLOGY_de.md](METHODOLOGY_de.md) sind die Regelquellen. Mit `python automation/refresh_workbook.py --dry-run` Quellmappe, Zielmappe und Backup prüfen (die Quellmappe wird nie überschrieben).
2. Lokale Inventur (getrennter manueller Schritt, nicht Teil des unbeaufsichtigten Wochenlaufs): `pwsh -NoProfile -File automation/list-models.ps1 -ModelsRoot <models-folder>` schreibt `gguf-liste.txt`, `model-list.json` und `artificial-analysis-models.json` in diesen Ordner (der Skript-Standard ist ein maschinenspezifisches Modellverzeichnis außerhalb des Repos; ausdrücklich setzen). `automation/monthly-prompt.md` ruft es nicht auf, weil seine Ausgaben außerhalb des Projektordners liegen. Die Quelle (`lms`, `api` oder `derived-from-filesystem`) im Inventurbericht nennen. `refresh_workbook.py` liest diese Dateien nicht: es behält den bisherigen lokalen Bereich und markiert ihn stets mit `not updated`.
3. Refresh: `python automation/refresh_workbook.py --run-date <JJJJ-MM-TT>` erzeugt die neue Arbeitsmappe und, sofern der Backup-Pfad noch nicht existiert, ein bytegleiches Backup. Bei neuen Explorer-CSVs zuerst `analysis/openrouter_explorer_profile.py` ausführen. Ohne Live-Quellen: `--offline` mit lokalen Snapshots aus `data/`. Ein Live-Abruffehler bricht den direkten Refresh mit einer Exception ab; eine fertige Arbeitsmappe braucht dann einen getrennten manuellen Lauf mit `--offline` gegen vorhandene Snapshots.
4. Prüfung: Mappe wieder öffnen (openpyxl), Fehlertoken und ZIP-Integrität prüfen, Sichtprüfung in LibreOffice; Bericht nach `review/`.
5. Abschluss: Laufeintrag mit Status in `automation/memory.md`, bei geänderten Prüfnachweisen die lokale `PROJECT_MANIFEST.md` aktualisieren (falls vorhanden; nicht versioniert), die Prüfbefehle aus [Installation und Einrichtung](#installation-und-einrichtung) ausführen (Ruff check und Format, Pyright, pytest, Text-Hygiene, Manifest-Hashes nur lokal).

Statuswerte eines Laufs: `SUCCESS`, `PARTIAL_SUCCESS`, `NO_UPDATE`, `FAILED`. Der Statusprüfer `python tools/check_monthly_run_status.py` liest die Laufdatensätze in `review/monthly-runs/` und die Memory-Einträge in `automation/memory.md` und gibt ein JSON-Verdikt aus (`verdict`, `evidence`, `reason`) für die aktuelle Kalenderwoche (Montag–Sonntag) und den letzten fälligen Montag 14:00 Uhr Ortszeit. Datensätze und Memory-Einträge werden zeitlich verglichen; der jüngste Lauf gewinnt. Eine Laufdatei braucht einen gültigen, nicht in der Zukunft liegenden Zeitstempel ab diesem Termin; ihr `status` ist der Prozessstatus des Wrappers, der fachliche Laufstatus kommt aus dem Memory-Eintrag mit derselben `Lauf-ID` (nur ein zeilenverankertes `Status:`-Feld zählt: `FAILED` ergibt `failed`, `SUCCESS`/`PARTIAL_SUCCESS`/`NO_UPDATE` ergeben `completed`, ein fehlender oder nicht passender Status ergibt `unknown`). Memory-Einträge brauchen Laufdatum und Uhrzeit (erstes Datumstoken der Überschrift; nicht in der Zukunft); ein Eintrag am Fälligkeitstag (Montag) braucht eine Uhrzeit ab 14:00, sonst ist er unverifiziert und ergibt `unknown`. Ein unverifizierter Eintrag oder Datensatz, der jünger als der letzte belegte Lauf sein könnte, sowie Datensatz und Memory-Eintrag in derselben Minute ergeben ebenfalls `unknown`.

Der headless-Weg schreibt nach `automation/start_monthly_run.ps1` einen Datensatz `review/monthly-runs/<JJJJ-MM-TT>.json` (versioniert) und ein Rohprotokoll `<JJJJ-MM-TT>.log` (gitignored). Der `status` im Datensatz ist der Prozessstatus des Wrappers (`status_scope=process_exit`), der Datensatz trägt die `run_id` (`Lauf-ID`), und der fachliche Laufstatus gehört in den Memory-Eintrag mit derselben `Lauf-ID`. Die einzige Promptquelle ist `automation/monthly-prompt.md`; das Skript legt Modell und Protokollpfad fest.

## Schnittstellen

### CLI: `automation/refresh_workbook.py`

| Option            | Beschreibung                                                                                                                             |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `--root ROOT`     | Repository-Wurzel (Standard: Ordner oberhalb von `automation/`)                                                                          |
| `--workbook PATH` | Quell-Arbeitsmappe (wird nie überschrieben)                                                                                              |
| `--output PATH`   | Neue datierte Zielmappe; darf noch nicht existieren (vorhandenes `--output` wird abgelehnt)                                              |
| `--backup PATH`   | Optionaler Backup-Pfad; kopiert die Quellmappe nur, wenn der Pfad noch nicht existiert (eine vorhandene explizite Datei bleibt unberührt |
| ↳                 | und wird nicht als Sicherung geprüft)                                                                                                    |
| `--data-dir PATH` | Verzeichnis der Snapshots (Standard: `data/`)                                                                                            |
| `--report PATH`   | JSON-Bericht des Kostenprofils                                                                                                           |
| `--run-date DATE` | Laufdatum als `JJJJ-MM-TT`                                                                                                               |
| `--offline`       | Lokale Snapshots aus `--data-dir` verwenden; keine HTTP-Anfragen                                                                         |
| `--dry-run`       | Nur Pfade prüfen und Plan ausgeben; nichts schreiben                                                                                     |

### Weitere Skripte und Werkzeuge

| Skript / Werkzeug                                                    | Zweck und Parameter                                                                   |
| -------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `analysis/openrouter_explorer_profile.py`                            | Token-/Kostenprofil aus den Explorer-CSVs; `--fetch-requests` lädt Request-Zahlen aus |
| ↳                                                                    | der OpenRouter-Analytics-API (Hilfe: `--help`)                                        |
| `analysis/openrouter_token_profile.py`                               | Tokenprofil aus dem OpenRouter-Aktivitätslog (empirische Grundlage)                   |
| `skills/monthly-price-benchmark-workbook/scripts/review_workbook.py` | Workbook-Konformitätsprüfung; Mappe bleibt unverändert, JSON-Bericht wird geschrieben |
| ↳                                                                    | und sein Ordner angelegt:                                                             |
| ↳                                                                    | `--workbook <path> --report <report.json> [--freshness-days N]`                       |
| `tools/check_monthly_run_status.py`                                  | JSON-Laufnachweis der aktuellen Woche (Montag–Sonntag, letzter fälliger Montag 14:00  |
| ↳                                                                    | Uhr Ortszeit) aus `review/monthly-runs/` und `automation/memory.md`                   |
| `tools/check_manifest_hashes.py`                                     | SHA-256-Tabelle in der lokalen `PROJECT_MANIFEST.md` prüfen (nur wenn vorhanden;      |
| ↳                                                                    | `--update` aktualisiert die Hashes)                                                   |
| `automation/start_monthly_run.ps1`                                   | Headless-Lauf über `opencode run --agent general --auto`; übernimmt `-RunDate`,       |
| ↳                                                                    | `-Model`, `-CatchUp`                                                                  |
| `automation/register_monthly_task.ps1`                               | Richtet die Windows-Aufgabe ein oder aktualisiert sie (wöchentlich montags, 14:00 Uhr |
| ↳                                                                    | Ortszeit; vorhandener Aufgabenname bleibt); `-Remove` entfernt sie; startet keinen    |
| ↳                                                                    | Lauf                                                                                  |
| `automation/list-models.ps1`                                         | Getrennte lokale LM-Studio-Inventur; schreibt `gguf-liste.txt`, `model-list.json` und |
| ↳                                                                    | `artificial-analysis-models.json` in `-ModelsRoot` (Standard: maschinenspezifisches   |
| ↳                                                                    | externes Modellverzeichnis; ausdrücklich setzen); `-SkipArtificialAnalysis`           |
| ↳                                                                    | überspringt den AA-Abruf; nicht vom Refresh gelesen                                   |
| `automation/set_openrouter_management_key.ps1`                       | Setzt `OPENROUTER_MANAGEMENT_KEY` in der User-Umgebung und prüft die Berechtigung     |
| `automation/start_llmster_daemon.ps1`                                | Startet den LM-Studio-Daemon (llmster) in der neuesten installierten Version          |

### Umgebungsvariablen (nur Namen, keine Werte)

| Variable                      | Genutzt von                                                                                                                  |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `ARTIFICIAL_ANALYSIS_API_KEY` | Artificial-Analysis-Abruf in `refresh_workbook.py` und `list-models.ps1`                                                     |
| `OPENROUTER_API_KEY`          | OpenRouter-Katalogabruf in `refresh_workbook.py`                                                                             |
| `OPENROUTER_MANAGEMENT_KEY`   | Nur `analysis/openrouter_explorer_profile.py --fetch-requests` und `set_openrouter_management_key.ps1`; für den              |
| ↳                             | Workbook-Refresh nicht erforderlich                                                                                          |
| `LM_API_TOKEN`                | Lokale LM-Studio-API in `list-models.ps1` (optional)                                                                         |
| `MONTHLY_RUN_MODEL`           | Modell-Override für `automation/start_monthly_run.ps1`                                                                       |

### Externe APIs und Datenquellen

| Quelle                          | Endpunkt / Bezug                                                                                         |
| ------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Artificial Analysis (Free Tier) | `https://artificialanalysis.ai/api/v2/language/models/free` (alle Seiten, nur Intelligence Index)        |
| OpenRouter-Katalog              | `https://openrouter.ai/api/v1/models?max_price=2` (ohne `category`/`zdr`)                                |
| OpenRouter-Analytics (optional) | `POST https://openrouter.ai/api/v1/analytics/query` (Metrik `request_count`); nur mit `--fetch-requests` |
| Lokale LM-Studio-Inventur       | `automation/list-models.ps1`; Ausgaben in `-ModelsRoot` (getrennt; nicht vom Refresh gelesen)            |
| OpenCode (GUI und headless)     | Kommando `/monthly-benchmark` bzw. `opencode run --agent general`                                        |
| Windows-Aufgabenplanung         | Externer Auslöser (wöchentlich montags, 14:00 Uhr Ortszeit); OpenCode V2 hat keinen Cron                 |

Die JSON-Ausgabe von `tools/check_monthly_run_status.py` enthält `checked_at`, `expected_run_at`, `expected_week`, `expected_week_start`, `expected_week_end`, `memory`, `evidence` (`run_record`, `memory` oder `none`), `verdict` (`completed`, `failed`, `running`, `stalled`, `missing`, `unknown`), `reason`, `process_status` (Wrapper-Datensatz), `run_status` (dokumentierter fachlicher Status), `run_records` sowie `premature_records`/`unverified_records`, falls vorhanden. Details zu Quellen, Matching, Kosten und Pareto stehen in [METHODOLOGY_de.md](METHODOLOGY_de.md).

## Installation und Einrichtung

Voraussetzungen:

- Windows mit PowerShell 7+ und Python 3.12; die Git-Hooks sind POSIX-sh für Git-Bash.
- Git und die versionierten Hooks: `git config core.hooksPath .githooks` oder `pwsh -NoProfile -File scripts\enable-hooks.ps1`. Ein lokaler Checkout unter `external/benchmarks` ist optional; der Refresh braucht ihn nicht (siehe Hinweis unten).
- Python-Pakete: `openpyxl` (wird von `automation/refresh_workbook.py` importiert) und die gepinnten Werkzeuge aus `requirements-ci.txt` (`ruff==0.17.5`, `pytest==9.2.0`, `pyright==1.1.414`, `pip-audit==2.10.1`, `openpyxl==3.1.5`), zum Beispiel installiert mit `python -m pip install -r requirements-ci.txt`. `pyproject.toml` enthält die Konfiguration für Ruff, pytest und Pyright und pinnt die Ruff-Version; Laufzeitabhängigkeiten deklariert das Repo dort nicht.
- OpenCode CLI für GUI- und headless-Lauf. Der Headless-Lauf nutzt Agent `general`; das Default-Modell in `automation/start_monthly_run.ps1` ist `opencode/gpt-6-luna` und lässt sich über `MONTHLY_RUN_MODEL` überschreiben.
- Optional: LibreOffice für die Sichtprüfung der Arbeitsmappe; optional LM Studio / llmster für die getrennte lokale Inventur (schreibt in `-ModelsRoot`, außerhalb des Repositories).

Minimale Schritte bis zum ersten Dry-Run:

```powershell
git clone <REPO-URL>
Set-Location <repo>
git config core.hooksPath .githooks
python automation/refresh_workbook.py --dry-run
```

Der Dry-Run löst nur die Pfade auf und gibt den Plan aus (Quellmappe, Zielmappe, Backup); er schreibt nichts und lädt keine Snapshots, auch nicht mit `--offline`. Das Repository enthält kein Submodul; ein lokaler Checkout unter `external/benchmarks` ist optional. `data/` und `backups/` sind lokal und gitignored; ein frischer Klon legt Snapshots beim Live-Lauf selbst an.

Prüfungen und Gates: Die versionierten Hooks unter `.githooks/` und die GitHub-Workflows unter `.github/workflows/` setzen dieselben Regeln durch. `pre-commit` blockiert Whitespace-Fehler, Geheimnis-Muster, verbotene E-Mail-Domains, Benutzerpfade und Schlüssel in neuen Zeilen, Ruff-Befunde und das Test-Gate (Ruff-Format, Pyright, Text-Hygiene, actionlint, pytest); `pre-push` blockiert Ruff-Befunde, Python-Syntaxfehler und eine abweichende SHA-256-Tabelle. Textdateien müssen LF ohne BOM verwenden. Einzelheiten stehen in [.githooks/README.md](.githooks/README.md) und `tools/githooks-test/README.md`.

Windows-Aufgabe einrichten oder aktualisieren (führt der Nutzer aus; startet keinen Lauf; der Aufgabenname bleibt `Monatlicher Benchmark-Abgleich (OpenCode)`, ein erneuter Aufruf überschreibt die bestehende Aufgabe mit dem wöchentlichen Trigger montags 14:00 Uhr Ortszeit):

```powershell
pwsh -NoProfile -File automation/register_monthly_task.ps1
# Entfernen: pwsh -NoProfile -File automation/register_monthly_task.ps1 -Remove
```

Schlüssel werden ausschließlich über Umgebungsvariablen bereitgestellt (siehe Tabelle oben); keine Werte in Dateien, Logs oder Berichte schreiben.

Prüfbefehle:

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

`actionlint` (separat installiert; ebenfalls Teil des Test-Gates) und `bash tools/githooks-test/testrun.sh` (Verhaltensproben der Hooks; braucht Git-Bash und gitleaks) ergänzen die Liste. Die Manifest-Prüfung läuft lokal nur, wenn die nicht versionierte `PROJECT_MANIFEST.md` vorhanden ist; in einem frischen Klon wird sie übersprungen.

## Weiterführende Dokumentation

- [METHODOLOGY_de.md](METHODOLOGY_de.md) – Datenquellen, Identität und Matching, Kostenrechnung, Pareto-Methode, Workbook-Aufbau, Gates.
- [CHANGELOG.md](CHANGELOG.md) – Änderungsnachweis des Projekts.
- [skills/monthly-price-benchmark-workbook/](skills/monthly-price-benchmark-workbook/SKILL.md) – verbindlicher Skill mit [Policy](skills/monthly-price-benchmark-workbook/references/policy.md).
- Lokale Projektakten (gitignored, nicht versioniert): `PLANUNG.md`, `MEMORIES.md`, `PROJECT_MANIFEST.md`.
- `docs/adr/` enthält angenommene Architekturentscheidungen: Wochen-Turnus montags (`0001`), gemeinsame Hook-/CI-Prüf-Baseline (`0002`), gitleaks ohne Ausnahmen mit History-Bereinigung (`0003`), GitHub-Veröffentlichung mit Bereinigung und Submodul-Ablösung (`0004`) sowie lokale Projektakten außerhalb des Repositories (`0005`).
- `docs/` enthält das ursprüngliche Pflichtenheft (`docs/Zusammenfassung Monatlicher Preis- und Benchmark-Abgleich.md`), die LM-Studio-Anleitung und weitere Dokumente; sie sind teils historisch und dienen als Herkunftsnachweis.
