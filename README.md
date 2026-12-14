# Automatisierter Benchmark-Abgleich

Kanonischer Projektordner des monatlichen Preis- und Benchmark-Abgleichs. Eigenstaendiges
Git-Repository mit einem einzigen Workspace-Root; die Automationslaeufe schreiben
ausschliesslich hier.

## Zweck

Einmal pro Monat wird der Preis- und Benchmark-Vergleich der OpenRouter-Modelle mit dem
Artificial-Analysis-Intelligence-Index und dem lokalen LM-Studio-Bestand aktualisiert.
Der Ablauf läuft in OpenCode.
Ergebnisse, Arbeitskopien, Snapshots und Pruefnachweise liegen hier; die Veröffentlichung 
nach aussen ist ein gesonderter, ausdrücklich freizugebender Schritt.

## Struktur

| Pfad                  | Inhalt                                                                                                                                     |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| `automation/`         | Automationsauftrag (`automation.toml`), Policy (`memory.md`), Betriebshilfen; `automation/archive/` enthält die historischen Codex-Skripte |
| `analysis/`           | reproduzierbare Auswertungen: `openrouter_token_profile.py` (Activity-Log) und `openrouter_explorer_profile.py` (Explorer-CSVs)            |
| `data/`               | nicht geheime Snapshots (Artificial Analysis), OpenRouter-Exporte, Verknuepfungen auf das lokale Modellinventar                            |
| `docs/`               | Pflichtenheft, LM-Studio-Anleitung, Abrechnungsreferenz                                                                                    |
| `review/`             | Pruef- und QA-Berichte sowie die zugehoerigen Renderbelege                                                                                 |
| `workbook/`           | Arbeitskopien, Backups und datierte Fassungen der Arbeitsmappe                                                                             |
| `backups/`            | Sicherungen vor Aenderungen an der Arbeitsmappe                                                                                            |
| `PROJECT_MANIFEST.md` | Zweck, Struktur, SHA-256-Pruefnachweis, Projektstatus                                                                                      |
| `CHANGELOG.md`        | Datei- und Änderungsnachweis (Keep a Changelog)                                                                                            |
| `COMPACTIONS.md`      | Zustands- und Entscheidungsprotokoll der Arbeitssitzungen                                                                                  |

Weitere Ordner: `archive/` enthält überholte, nicht gelöschte Workbook-Fassungen, `automation/archive/` die historischen Codex-Skripte, `tests/` die pytest-Tests der Projektlogik und `.opencode/` das GUI-Kommando `/monthly-benchmark`.

## Versionierung

Eingebunden sind Konfiguration, Skripte, Policy und Memory, Daten-Snapshots, Arbeitsmappen,
Backups sowie Review-Berichte. 
Nicht eingebunden sind regenerierbare QA-Render-, Profil- und Cache-Artefakte (siehe `.gitignore`); 
ihre Pruefnachweise stehen in `review\*.md` und in der SHA-256-Tabelle des `PROJECT_MANIFEST.md`.

Werkzeuge:

```powershell
python -m ruff check .                                   # Lint (Konfiguration in pyproject.toml)
python -m pytest -q                                      # Tests dieses Projekts
python tools\check_manifest_hashes.py                    # Prueft die SHA-256-Tabelle des Manifests
python tools\check_monthly_run_status.py                 # Laufnachweis des aktuellen Monats
pwsh -NoProfile -File automation\list-models.ps1          # Aktualisiert die lokale Modellinventur (Ausgabe in D:\LLM-Modelle\Llama-GGUF)
git log --oneline                                        # Aenderungsverlauf
```

## Abhaengigkeit zum Projekt Benchmarks

Die gemeinsame Identitaets- und Inventarlogik kommt als **Gitsubmodul** aus dem
Benchmarks-Projekt (`external/benchmarks`, Quelle `../Benchmarks`, gepinnter Commit, flacher
Klon). Damit gibt es genau eine Implementierung - eine eigene zweite Logik im Projekt waere
die eigentliche Driftquelle.

Die **Bring-Schuld** liegt beim Benchmarks-Projekt: dessen `post-commit`-Hook hebt den
Submodul-Pointer nach jedem Commit auf `main` automatisch an und committet ihn hier. Dieses
Projekt muss nichts selbst nachziehen; der Monatslauf aktualisiert den Pointer vor dem
Laufbeginn mit `git -c protocol.file.allow=always submodule update --remote external/benchmarks`.

Nicht im Submodul ist `data/model_registry.yaml`: die Datei enthaelt konkrete Nutzerpfade und
darf vom Privacy-Gate des Benchmarks-Projekts nicht versioniert werden. Sie wird zur Laufzeit
optional von dort gelesen, sonst greift der Quantisierungs-Fallback.

Das Benchmarks-Projekt selbst wird **nicht geschrieben**.

## Ausgabebereich

Der Lauf schreibt ausschliesslich in diesen Projektordner: Arbeitskopien unter `workbook\`,
Snapshots unter `data\`, Reviewberichte unter `review\` und die Automation-Memory unter
`automation\`. Es gibt **keine Veroeffentlichung nach aussen** - insbesondere wird nichts
unter dem Benutzerverzeichnis `Documents` geschrieben, gelesen oder veraendert. Das Ergebnis
bleibt im Projektordner und wird von dort bei Bedarf uebernommen.

## Automationskonfiguration

- `.opencode/commands/monthly-benchmark.md`: Kommando für die OpenCode GUI.
- `automation/monthly-prompt.md`: einzige Promptquelle für GUI und headless-Lauf.
- `automation/start_monthly_run.ps1`: headless-Aufruf von `opencode run`; letzte Stelle für Modell und Protokollpfad.
- `tools/check_monthly_run_status.py`: Laufnachweis aus `review/monthly-runs/` und `automation/memory.md`.
- `skills/monthly-price-benchmark-workbook/`: verbindlicher Skill und `references/policy.md`, jetzt projektlokal.

OpenCode V2 hat keinen eigenen Cron. Die Windows-Aufgabe „Monatlicher Benchmark-Abgleich (OpenCode)“ löst am 1. des Monats um 14:00 Uhr aus; `automation/register_monthly_task.ps1` richtet sie ein und entfernt sie mit `-Remove`. Der erste Lauf ist für den 01.01.2027 vorgesehen; bis dahin gab es keinen planmäßigen Lauf. Die alten Codex-Automationen sind historisch.

## Links
Dokumentation API-Schnittstelle Artificial Analysis, Free Account:
https://artificialanalysis.ai/data-api/docs/reference#getLanguageModelsFree

Alternativ zum API-Zugang siehe installiertes MCP-Tool von AA in Claude, Codex und OpenCode.
