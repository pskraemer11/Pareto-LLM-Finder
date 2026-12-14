=============== Compaction 14.10.2026 / 14:20 ================
## Objective
- **Current:** Production-ready monthly model/price comparison, preserving complete AA benchmark coverage while narrowing the OpenRouter price catalog.
- **Completed:** V22 workbook repair evidence recorded; next-run OpenRouter API filter set in the refresh code, project instructions, and active monthly automation.

## Important Details
- **Decision:** Use `https://openrouter.ai/api/v1/models?category=programming&max_price=1&zdr=true`. `max_price` limits prompt/input price to $1/M tokens, not output price; `zdr=true` selects models with ZDR endpoints. Account guardrails remain additional. Filter applies only to OpenRouter; keep the AA dataset and unmatched AA-only rows.
- **Bug / Finding:** V22 connects E4 to chart boundary helper series and withholds task cost when cache-read price is missing; such rows stay out of chart/Pareto. The review reports 208 cost-verified candidates and 9 Pareto points. A fresh post-save LibreOffice reopen remains `qa_pending` after a crash/UNO rejection.
- **Verification:** Filtered URL, request key forwarding, and provenance passed an offline mocked-fetch test; Python compile and project/active-automation TOML checks passed. No live API request or workbook refresh was performed for the filter change.

## Work State
### Completed / Active / Blocked
- Completed: Active automation `monatlicher-preis-und-benchmark-abgleich` updated and remains ACTIVE on its existing monthly schedule; pre-change copies of the three project automation files were saved.
- Active: V22 is the newest workbook artifact; AA coverage is intentionally not filtered by the OpenRouter query.
- Blocked: None. V22’s independent LibreOffice fresh-reopen QA is pending, not passed.

## Next Move
1. On the next authorized refresh, fetch the filtered OpenRouter catalog, record count and exact-match coverage, keep AA-only rows, and rerun workbook/Calc QA including a fresh LibreOffice reopen.

## Relevant Files
- `automation/refresh_workbook_20261013.py`: filtered OpenRouter request and query provenance.
- `automation/memory.md`, `automation/automation.toml`: future-run policy and query scope.
- `review/workbook_chart_and_cache_fix_20261014_v22.md`: V22 evidence and remaining QA caveat.
- `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v22.xlsx`: latest workbook artifact.
- `CHANGELOG.md`: file-level record for this compaction.

=============== Compaction 15.10.2026 / 17:35 ===============
## Objective
- **Completed:** Prevent the AA Coding chart from being displaced or hidden after changing E4 and recalculating in LibreOffice Calc.

## Root Cause
- In V26, the Intelligence chart anchor was inside the hidden helper columns O:AN while the Coding chart began in visible column AO. Calc collapsed the hidden columns during its XLSX roundtrip, placing both charts at the same visible X position. The Coding chart was then pushed down to roughly row 97, outside the initially visible area.
- F9 changes the filtered point data; the apparent disappearance was a chart-layout collision, not missing benchmark or cost data.

## Changes and Verification
- The generator now anchors the charts at AO5 and AZ5. The UNO postprocessor additionally aligns their native DrawPage shapes side by side, after calculation and before save.
- V28 preserves E4=30. On an isolated copy, changing E4 to 50 and recalculating changed visible pairs from 142/68 (Intelligence/Coding) to 179/90. After Calc save/reopen, both charts remained with 12 and 10 series, side-by-side anchors, working boundary series, zero formula errors, and valid ZIP structure.
- A single-sheet A3 landscape Calc PDF render visually showed both charts, Pareto labels and USD axes. The ordinary sheet-capture tool still selected another sheet and was not used as evidence.
- Original V27 remained unchanged; a byte-identical backup was created before V28.

## Work State
- **Latest output:** `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v28.xlsx`.
- **Report:** `review\workbook_chart_position_after_f9_20261015_v28.md`.
- **Source changes:** `automation\refresh_workbook_20261013.py`, `automation\apply_calc_xy_labels.py`, and `automation\memory.md`.
- **Next:** Use the same visible-anchor and post-Calc placement procedure for future refreshes; preserve the user-facing workbook as a separate external synchronization step.

=============== Compaction 03.11.2026 / 03.11.2026 18:38 ===============
## Objective
- **Completed:** Die monatliche Automation wieder lauffaehig machen: still abgebrochene Laeufe vom 01.10. und 01.11.2026 diagnostizieren, die aktive Konfiguration an den Projektstand angleichen und den Termin gegen einen geschlossenen Rechner bzw. eine geschlossene App absichern.

## Root Cause
- Der Lauf vom 01.11.2026 startete erst um 15:43 statt 09:00 Uhr, weil die Codex-App um 09:00 nicht aktiv war (erste Session des Tages 14:51). Der Lauf brach nach 30 Sekunden ab; der Turn blieb ohne Fehlermeldung auf `inProgress`, es gab keine Workbook- und keine Memory-Aenderung.
- Die aktive App-Konfiguration enthielt in `cwds` nur `...\Python-Projekte\Benchmarks`, sodass der kanonische Projektordner fuer den Lauf nur lesbar war. `target.project_id` zeigte auf die nicht mehr existierende ID `b1bf0891-d06d-4d0b-9289-0c577acca48d`. Das Modellfeld wurde nicht durchgesetzt (01.10.: `gpt-5.6-luna`/openai als damaliger globaler Standard; 01.11.: `deepseek/deepseek-v4.1-flash-1017`/openrouter).
- Der Prompt verlangte den `OPENROUTER_MANAGEMENT_KEY` und verbot den `OPENROUTER_API_KEY` fuer Benchmarkabfragen, obwohl die Policy ihn als nicht erforderlich fuehrt. Die Schnittstelle akzeptiert den normalen API-Key (am 03.11.2026 verifiziert).

## Changes and Verification
- App- und Projektkonfiguration: `cwds` um den kanonischen Projektordner erweitert, `target.project_id` auf `01a135c2-1b1e-7272-adbd-ce2c3ff9b76a` gesetzt, `model` provider-qualifiziert auf `opencode-go/gpt-6-luna` (im aktuellen Proxy-Katalog vorhanden), `published_workbook`, `working_workbook` und `openrouter_log` auf real existierende Dateien gezogen, AA-Snapshot-Fallback auf den Stand 13.10.2026 aktualisiert.
- App-Memory mit der Projektkopie synchronisiert (13 auf 23 Abschnitte); Prompt- und Policy-Widerspruch zum Management-Key entfernt. Backups in beiden Ordnern.
- Absicherung Termin: Windows-Aufgabe `Codex Desktop Autostart (Monatslauf)` startet die App bei der Anmeldung (Verzögerung 2 Minuten); Waechter-Automation `monatlicher-preis-und-benchmark-abgleich-watchdog` prueft am 2. des Monats 14:00 den Stand und holt einen ausgefallenen Lauf nach.
- Verifiziert: TOML-Parse beider Automationsdateien, Memory-Identitaet Projekt/App, Probelauf von `check_monthly_run_status.py` (erkennt den 01.11.-Abbruch als `stalled`), manueller Start der Aufgabenplanung (`LastTaskResult 0`), Live-Abruf von `/api/v1/benchmarks` (HTTP 200, 41/152/109 Datensaetze) und `/api/v2/language/models/free` (HTTP 200, 4 Seiten).

## Work State
- **Naechster Termin:** 01.12.2026 14:00 (Monatslauf), 02.12.2026 14:00 (Waechter) - beide Termine am 03.11.2026 auf Nutzerwunsch in den Nachmittag verlegt.
- **Entschieden 03.11.2026:** Datierte Dateinamen bleiben; jede freigegebene Synchronisierung erzeugt eine neue datierte Datei im selben Publikationsordner, bestehende werden nie ueberschrieben, aeltere bleiben bis zur ausdruecklichen Loeschungsanweisung liegen. Die Konfiguration nutzt dafuer Ordner und Namensmuster statt eines festen Dateinamens. Neustart der Codex-App noetig, damit die App die neuen Automationsdateien und die Task-Konfiguration einliest.
- **llmster-Daemon, Updatefestigkeit und lms-Kompatibilitaet (03.11.2026):** Die Anmeldeaufgabe startet das Skript `automation\start_llmster_daemon.ps1`, das die hoechste installierte llmster-Version neu ermittelt - llmster-Updates brechen den Autostart damit nicht mehr. GUI und Daemon koennen nicht gleichzeitig laufen; nach dem Beenden der LM-Studio-Anwendung startet der Daemon erst beim naechsten Anmelden oder Inventurlauf.  Die Anmeldeaufgabe `LMStudioDaemon` zeigte auf eine geloeschte llmster-Version (`0.0.12-1`, Ergebnis `0x80070002`); die neue Aufgabe `LLMStudio Daemon (llmster)` startet die installierte Version 0.0.25-1; die veraltete Aufgabe `LMStudioDaemon` wurde am 03.11.2026 entfernt. Gemessen: das CLI der installierten App (`~\.lmstudio\bin\lms.exe`) arbeitet mit dem Daemon, das llmster-Bundle vom 06.10.2026 im PATH laeuft in einen Timeout. Ohne Daemon liefert das Skript `derived-from-filesystem`. - **Inventarskript, lms-Versionskonflikt und AA-Abdeckung (03.11.2026):** Das Inventarskript liegt jetzt als einzige Kopie im versionierten Projektordner (`automation\list-models.ps1`); die D:-Kopien sind entfernt.  Auf dem Rechner liegen vier `lms.exe`; ueber den PATH kommt das veraltete llmster-Bundle vom 06.10.2026, das ohne Antwort haengt - das Skript umgeht den PATH und nutzt das Binary der laufenden App. `LM_API_TOKEN` liegt in der User-Umgebung (API-Fallback). Die Modellliste fuehrt `pathAbsolute`; Abstimmung 72 Dateien gegen 48 LM-Studio-Modelle (31 ohne Eintrag: 25 Sidecars, 6 nicht indexierte Hauptmodelle).  Die lokale Inventur laeuft ueber `D:\LLM-Modelle\Llama-GGUF\list-models.ps1` (72 GGUF-Dateien; `lms ls --json` haengt aktuell, daher `derived-from-filesystem`); das Skript holt zusaetzlich den vollstaendigen Artificial-Analysis-Free-Tier-Datensatz (723 Datensaetze, Indexversion 5, am 03.11.2026 nach `data\` kopiert). Der Free-Tier liefert nur 95 Intelligence-Indizes und keine Coding-/Agentic-Indizes - diese kommen aus dem OpenRouter-AA-Transport, die Werte vom 13.10. bleiben Stale-Fallback.
- **Keine Veroeffentlichung (03.11.2026):** Der Veröffentlichungsordner unter `Documents` ist aus der Automationskonfiguration entfernt. Der Lauf schreibt ausschließlich in den kanonischen Projektordner; die Defender-Einstellung (Controlled Folder Access) bleibt unangetastet.
- **Submodul und Bring-Schuld (03.11.2026):** Die gemeinsame Identitaets- und Inventarlogik kommt aus dem Gitsubmodul `external/benchmarks` (Quelle `../Benchmarks`, gepinnter Commit, flacher Klon). Das Benchmarks-Projekt liefert: sein `post-commit`-Hook hebt den Pointer nach jedem Commit auf `main` automatisch an und committet ihn hier. `data/model_registry.yaml` bleibt aussen, weil die Datei konkrete Nutzerpfade enthaelt und vom Privacy-Gate nicht versioniert werden darf.
- **Versioniert (03.11.2026):** Der kanonische Projektordner ist ein eigenes Git-Repository (Branch `main`, Hooks über `core.hooksPath=.githooks`, Commit `f28d36c` mit 166 Dateien). Die Automationslaeufe schreiben nur noch in diesen Ordner (`cwds`); das Benchmarks-Projekt wird gelesen, nicht geschrieben. Jeder Monatslauf committet seine Artefakte.
- **Archiviert (03.11.2026):** Die Einmal-Artefakte des Workbook-Refreshs vom 13.10.2026 (`refresh_workbook_20261013.py` und drei Vorstaende) liegen jetzt unter `automation/archive/` mit README. Der Monatslauf verweist nicht darauf; `automation/apply_calc_xy_labels.py` bleibt im aktiven Ordner.
- **Hinweis:** Artificial Analysis schaltet die geerbten `/api/v2/data/*`-Endpunkte am 04.11.2026 ab (danach HTTP 410). Das Projekt nutzt bereits den unterstuetzten Ersatzendpunkt `/api/v2/language/models/free`.

## Relevant Files
- `automation/automation.toml`, `automation/memory.md`: kanonische Projektkopie der Automationskonfiguration und der Policy.
- `automation/check_monthly_run_status.py`: Statuspruefung fuer den Waechter.
- `automation/start_codex_app.ps1`: Startskript der Anmeldeaufgabe.
- `PROJECT_MANIFEST.md`, `CHANGELOG.md`: Dokumentation und Dateinachweis.

=============== Compaction 10.12.2026 / 20:00 ===============
## Objective
- **`automatisierter Benchmark-Abgleich` refaktorieren und den monatlichen Lauf in OpenCode verankern.** Nach dem Audit hat der Nutzer Strategie B (direkt OpenCode), das gesonderte Sichten und Committen des Dirty Tree sowie Archivieren statt Löschen gewählt.

## Root Cause
- Letzte geprüfte Arbeitsmappe war v28 vom 15.10.2026; die Läufe am 01.11. und 01.12.2026 erzeugten keine Ausgabe. Der Statusprüfer meldete `missing` für Dezember, die Windows-Aufgabe `Codex Desktop Autostart (Monatslauf)` ist deaktiviert.
- Der Refresh existierte nur als langer Prompt; die letzte konkrete Implementierung lag als 107 KB-Backup unter `backups/20261015/`, während `automation/archive/` und die dort beschriebene README nicht existierten.
- Der Dirty Tree enthielt die nicht committete Hook-Umstellung vom 21.11., neue Datenexporte bis 12.2026 und eine verschleierte Verzeichnisumbenennung `OpenCode_Zen` nach `OpenCode_Go+Zen`.
- Im Sheet `Benchmarks` war die Dimension bis Zeile 1.048.576 deklariert (11.051 belegte Zellen); 14 Workbook-Fassungen lagen im aktiven Ordner.

## Changes and Verification
- Drei getrennte Commits für den Dirty Tree: Hooks/Doku/Tool-Konfiguration, Token-Exporte, bytegleiche Umbenennung des Zen-Snapshots. Kein `git add -A`, keine Verwerfung. Zwei `.lnk`-Dateien und ein Review-Artefakt mit echten Pfaden blieben bewusst unversioniert.
- `automation/refresh_workbook.py` aus der Backup-Fassung wiederhergestellt: CLI statt hart codierter Pfade, neueste datierte Quelle, Schutz gegen Überschreiben, rekursive Offline-Snapshots, `--dry-run` ohne Schreibzugriff. Vier konkrete Pfade in Zellennotizen durch Platzhalter ersetzt. `tests/` mit 18 Tests; `pytest` auf den Projektordner begrenzt, weil die Submodul-Conftest sonst die Sammlung abbricht.
- OpenCode-Steuerung im Projekt: `/monthly-benchmark`, `automation/monthly-prompt.md`, `automation/start_monthly_run.ps1`, `tools/check_monthly_run_status.py`. Belegt: OpenCode V2 hat keinen Cron; `opencode run` ist der headless-Einstieg.
- 14 überholte Workbook-Fassungen per `git mv` nach `archive/workbook/`; nichts gelöscht. Der Refresh findet v28 weiterhin automatisch.
- Verifiziert: Ruff, 18 pytest-Tests, Manifest-Pruefnachweis (29 Artefakte), Statuspruefer (`missing`), `--dry-run` und `--dry-run --offline` ohne Schreibzugriff, PowerShell-Parser des Wrappers. Alle Pre-Commit-Hooks grün. Kein Push.

## Work State
- **Commits:** `c8b7859`, `e8f2b56`, `927903d`, `f07ebf9`, `35a21b3`, `1e7b2af`.
- **Offen:** Die Windows-Aufgabenplanung für den 1. des Monats 14:00 ist noch nicht eingerichtet; der Nutzer muss den Auslöser freigeben. Die alten Codex-Automationen und -Skripte bleiben historisch erhalten. Im Submodul `external/benchmarks` gibt es eigene uncommittete Änderungen, die nicht angefasst wurden. Die Arbeitsmappe selbst wurde inhaltlich nicht verändert; die Bereinigung überflüssiger Zeilen bleibt eine gesondert freizugebende Refresh-Änderung.

## Relevant Files
- `automation/refresh_workbook.py`, `tests/`: reproduzierbarer Refresh und Regressionstests.
- `.opencode/commands/monthly-benchmark.md`, `automation/monthly-prompt.md`, `automation/start_monthly_run.ps1`, `tools/check_monthly_run_status.py`: OpenCode-Ablauf.
- `archive/workbook/README.md`, `CHANGELOG.md`, `AGENTS.md`, `README.md`: Nachweis und Dokumentation.

=============== Compaction 10.12.2026 / 20:44 ================
## Objective
- **Current:** Abschluss der Refaktorierung und Vorbereitung eines Probelaufs von `/monthly-benchmark`.
- **Completed:** `CHANGELOG.md` um die fehlenden aktuellen Aenderungen ergaenzt, die Markdown-Tabelle auf konsistente Spaltenbreite geprueft. Die unabhaengige Abschlusspruefung durch `tester` liegt vor.

## Important Details
- **Decisions:** Kein Push, kein Eingriff in die Windows-Aufgabenplanung, keine Aenderung am Submodul. Fuenf neue OpenRouter-Exporte in der Arbeitskopie bleiben unversioniert und sind nur im Changelog vermerkt.
- **Finding:** Der Monatslauf Dezember ist weiterhin `missing`, weil der externe Ausloeser fehlt. Das ist kein Defekt des Refresh-Skripts.
- **Architecture:** OpenCode V2 hat keinen Cron; `opencode run` ist der headless-Einstieg. Die Promptquelle liegt nur in `automation/monthly-prompt.md`; das GUI-Kommando verweist darauf.

## Work State
### Completed
- Acht Commits (`c8b7859` bis `293f3d4`); Ruff, 18 pytest-Tests, Manifest 29/29, Dry-Run und Offline-Dry-Run ohne Schreibzugriff, Statuspruefer. Alles durch `tester` bestaetigt.
### Active
- Changelog und Compactions werden in dieser Sitzung ergaenzt.
### Blocked
- Windows-Aufgabe am 1. des Monats 14:00 und Deaktivierung der alten Codex-Automationen brauchen Nutzerfreigabe.

## Next Move
1. Probelauf von `/monthly-benchmark` im mit dem Nutzer abgestimmten Umfang; danach Statuspruefer erneut ausfuehren.

## Relevant Files
- `CHANGELOG.md`: Abschlusstabelle mit allen aktuellen Aenderungen.
- `COMPACTIONS.md`: dieser Block.
- `automation/monthly-prompt.md`, `.opencode/commands/monthly-benchmark.md`: Ziel des Probelaufs.

## Important Context
- Keine Geheimnisse und keine echten Nutzerpfade in den Records. Kein Push.

=============== Compaction 14.12.2026 / 17:39 ===============
## Objective
- **Current:** Betriebsprüfung des Repos nach dem 11./12.12.-Umbau; die vom Nutzer benannten Befunde beheben.
- **Completed:** Manifest-Prüfer tolerant, Monatsstatus 12/2026 belegt, Same-Day-Schutz im Refresh, Review-Bericht 11.12., historische Codex-Skripte archiviert, Doku nachgezogen.

## Important Details
- **Decisions:** Legacy-Dateien liegen unter `automation/archive/` (nicht `backups/`) mit erklärendem README; `set_openrouter_management_key.ps1` bleibt aktiv. Ein explizit vorhandenes `--output` wird abgelehnt (fail-closed); ein explizit vorhandenes `--backup` bleibt ohne Überschreiben toleriert. Der Statusprüfer nennt die Belegart im Feld `evidence` (`run_record`/`memory`/`none`) statt neuer Verdiktnamen.
- **Finding:** Die XLSX-Differenz 678.138 → 692.524 Byte stammt aus dem LibreOffice-Öffnen/Speichern des Nutzers am 13.12.2026, nicht aus der Pipeline. Der Review-Bericht notiert außerdem, dass `Kostenprofil OpenRouter!I10` (116,154197) nicht die Summe von `I8`+`I9` (95,57414) ist; das Blatt führt `I10` als Log-Gesamtsumme, fachlich nicht nachgerechnet.
- **Architecture:** Aktiver Statusprüfer ist harness-neutral (`tools/check_monthly_run_status.py`); die Codex-Datenbankfassung liegt archiviert. Der Monatslauf startet extern über die Windows-Aufgabe und `automation/start_monthly_run.ps1`.

## Work State
### Completed
- `tools/check_manifest_hashes.py` toleriert beliebige Leerzeichen in Tabellenzellen und erhält die Polsterung bei `--update`; neu `tests/test_manifest_hashes.py` (3 Tests).
- `tools/check_monthly_run_status.py` mit `evidence`-Feld; `automation/memory.md` dokumentiert die Läufe 10.12. und 11.12.2026 (Status `PARTIAL_SUCCESS`, Datenquellen, Nachtrag LibreOffice); Prüfer meldet `completed` mit `evidence: memory`.
- `automation/refresh_workbook.py`: `_next_free_path` nummeriert Zielmappe und Backup am selben Tag weiter; Dry-Run belegt `_v3` und `backup_…_v2` ohne Schreibzugriff.
- Drei Codex-Dateien nach `automation/archive/` verschoben, `ROOT` auf `parents[2]` angepasst, README dort.
- `review/workbook_refresh_20261211.md` erstellt (Struktur-QA, 1.758 Formeln, 0 gespeicherte Fehler, Diagramm-Caches, LibreOffice-Render; SHA-256 vor/nach identisch `5314F02E…`).
- `README.md`, `PROJECT_MANIFEST.md`, `CHANGELOG.md`, `PLANUNG.md` nachgezogen; Manifest-Prüfnachweis 26/26.
### Active
- Commit-Vorschlag liegt beim Nutzer; kein Commit, kein Push.
### Blocked
- (keine)

## Next Move
1. Freigabe des Nutzers für die Commit-Gruppen abwarten: Werkzeuge+Tests, Archivierung, Doku/Policy, Daten/Workbook.
2. Ersten planmäßigen Lauf am 01.01.2027 beobachten; danach entsteht die erste Datei unter `review/monthly-runs/`.

## Relevant Files
- `tools/check_manifest_hashes.py`, `tools/check_monthly_run_status.py`, `automation/refresh_workbook.py`
- `tests/test_manifest_hashes.py`, `tests/test_monthly_run_status.py`, `tests/test_refresh_workbook.py`
- `automation/archive/` (drei Skripte + README), `automation/memory.md`
- `review/workbook_refresh_20261211.md`, `PROJECT_MANIFEST.md`

## Important Context
- Branch `main`, HEAD `8abacbd`, kein Remote. Der Submodul-Zeiger `external/benchmarks` zeigt `m` und bleibt unberührt.
- Unversioniert außerhalb des Auftrags: 12 neue `data/OpenAI_Codex/*.csv`, `.lnk`-Umzug `OpenCode_Zen` → `OpenCode_Go+Zen` (byte-identisch), `workbook/Pareto AA Index vs task costs 20261213.png`, `backups/Turnus überprüfen.md` (Codex-Chatprotokoll).
- `automation/monthly-prompt.md` Schritt 10 verlangt einen Commit der Artefakte; das steht im Spannungsverhältnis zur globalen Regel „Commit nur auf Anweisung“. Offen, nicht geändert.
- Prüfstand: Ruff grün, 68 pytest-Tests grün, Manifest 26/26, Statusprüfer `completed` (evidence: memory).

=============== Compaction 14.12.2026 / 20:24 ===============
## Objective
- **Current:** Pareto-Auswertung in zwei Gruppen umbauen (Nutzerentscheid vom 14.12.2026) und die geänderte Arbeitsmappe erzeugen.
- **Completed:** Code-Umbau in `automation/refresh_workbook.py`, neuer Refresh-Lauf, visuelle Prüfung per Subagent (inklusive Farbkorrektur), Doku nachgezogen.

## Important Details
- **Decisions:** Free-Modelle (Prompt- und Output-Preis beide exakt 0 USD, `is_free_price`) bilden eine eigene Pareto-Gruppe; nur das Free-Modell mit der höchsten Intelligence gewinnt (`best_free_candidate`, erster bei Gleichstand), markiert als `JA (Free)` in hellblau und als oranger Einzelpunkt im Diagramm. Die bezahlte Pareto-Grenze (`JA`, grün) wird nur aus Modellen mit Prompt- oder Output-Preis > 0 gebildet. Begründung des Nutzers: Free-Modelle sind bei OpenRouter volatil und wechseln oft schneller als im Monatsturnus; das starke Free-Modell Muse Ember 1.1 (Intelligence 41) hatte die Grenze bei Kosten 0 auf 3 Punkte reduziert (formal korrekt, aber unerwünscht).
- **Finding:** Calc zeichnet die XY-Hauptserie über die einpunktigen Beschriftungsserien. Ein gleich großer oranger Free-Marker erschien im PDF daher nur als blauer Punkt mit dünnem orangen Rand; erst Größe 9 erzeugt einen dicken orangen Ring um den kleinen blauen Kern (visuell per Subagent bestätigt). Die Markierungsgröße ist deshalb bewusst größer als die der Hauptserie.
- **Architecture:** Unverändert: AA liefert Intelligence, OpenRouter Identität und Preise; die Free-Erkennung nutzt dieselben Preise wie `price_values` (kein `:free`-Namensmuster). Leere Gruppen sind zulässig (kein Free-Modell oder keine bezahlte Frontier → keine Linie bzw. kein Free-Punkt).

## Work State
### Completed
- `is_free_price` und `best_free_candidate` neben `pareto_frontier`; Kandidatentrennung in `rebuild_comparison_sheet` und `rebuild_aa_intelligence_cost_chart`; Linienserie nur über bezahlte Punkte, separate beschriftete Ein-Punkt-Serie des Free-Siegers; Statistik um `pareto_free_rows`/`pareto_free_points`; Fußnoten und `qa`-Ausgabe angepasst.
- Tests: 3 neue Tests (Free-Erkennung, Bezahlten-Frontier unbeeinflusst vom Free-Sieger, deterministische Auswahl inkl. Leerfall); bestehende Erwartung an die Chart-Statistik angepasst. 71 Tests grün.
- Refresh-Lauf 14.12.2026: `…_aktualisiert_20261214_v3.xlsx` (681.555 Byte), AA 800 Datensätze, OpenRouter 182 Modelle, 329 Tabellenzeilen, 97 Diagrammzeilen; Ergebnis 6 bezahlte Pareto-Punkte und Free-Sieger Muse Ember 1.1 (Max) mit Intelligence 41. Die `_v2` desselben Tages (erster Lauf, Free-Marker Größe 6) blieb durch den Same-Day-Schutz erhalten und ist eine überholte Zwischenfassung.
- Visuelle Prüfung durch `coder`-Subagent an den PNGs der Fassung `_v3`: Linie nur über bezahlten Punkten, kein Segment zum Free-Punkt, alle sechs Beschriftungen vorhanden, `JA (Free)`-Zeile hellblau lesbar; nach der Vergrößerung des Free-Markers auch die Farbgebung bestanden. Render-Artefakte unter `review/render_20261214/` (gitignored).
- Doku: `automation/memory.md` (Abschnitt 2026-12-14), `CHANGELOG.md`, `PLANUNG.md` Abschnitt 9, `PROJECT_MANIFEST.md` (Stand 20:19, Hashes aktualisiert).
### Active
- Commit-Vorschlag liegt beim Nutzer; kein Commit, kein Push.
### Blocked
- (keine)

## Next Move
1. Freigabe für die Commit-Gruppen abwarten: Werkzeuge, Daten/Workbook, Doku.
2. Entscheiden, ob die Zwischenfassung `_20261214_v2.xlsx` samt `.backup_20261214.xlsx` unversioniert bleibt oder nach `archive/` wandert.
3. Ersten planmäßigen Lauf am 01.01.2027 über die Windows-Aufgabe beobachten.

## Relevant Files
- `automation/refresh_workbook.py`: `is_free_price`, `best_free_candidate`, beide Pareto-Builder, Chart-Serien.
- `tests/test_refresh_workbook.py`: neue Gruppentests.
- `workbook/…_aktualisiert_20261214_v3.xlsx` und `.backup_20261214_v2.xlsx`; Snapshots `data/*20261214.json`.
- `automation/memory.md`, `CHANGELOG.md`, `PLANUNG.md`, `PROJECT_MANIFEST.md`, `COMPACTIONS.md`.

## Important Context
- Branch `main`, HEAD `115f578`, kein Remote; Submodul `external/benchmarks` (`m`) unberührt.
- Die Hauptsitzung kann keine Bilder empfangen („No endpoints found that support image input“ beim Modell-Routing); die visuelle Prüfung lief daher über einen Subagenten mit Bild-Input. Strukturelle Belege (Diagramm-XML, Hilfszellen, Caches) lagen unabhängig vor.
- `staging/render_20261214.ps1` ist ein gitignored Einmal-Helfer für den LibreOffice-Render (Guard verlangt literal Pfade und `Start-Process`; das Skript prüft am Ende fälschlich die alte `_v2`-PDF-Bezeichnung, die Konvertierung selbst lief korrekt nach `_v3`).
- Prüfstand: Ruff grün, 71 pytest-Tests grün, compileall ok, Manifest 26/26, Statusprüfer `completed` (evidence: memory), `git diff --check` sauber.

=============== Compaction 14.12.2026 / 21:17 ===============
## Objective
- **Current:** Nutzermeldung zur X-Achsensteuerung (`E4`) im Blatt `AA Intelligence vs OR Kosten` aufklären und den Blatt-Hinweis verbessern.
- **Completed:** Empirische Diagnose per Subagent (Dateiwege A–E und UNO-Live-Edit), Hinweistexte geschärft, Arbeitsmappe `_v4` offline neu erzeugt, `.gitignore` um `staging/` ergänzt.

## Important Details
- **Decisions:** Die MAX-Untergrenze bleibt (Nutzerentscheid): `P104 =MAX($E$4,MAX($V$6:$V$11))` hält die Achse mindestens bis zum größten bezahlten Pareto-X, damit die Pareto-Linie immer vollständig sichtbar bleibt. Kein Logik-Umbau, keine Änderung am Achsenmechanismus.
- **Finding:** Die Steuerung funktioniert im Live-Edit vollständig (UNO: `E4` = 100 gesetzt → `P104` sofort 100 ohne `calculateAll()`, Achse bis `$120,00`). Zwei Fallstricke erklären die Meldung: (1) `E3` ist Teil der Verbindung `A3:M3` und keine Steuerzelle — alle Formeln zeigen auf `$E$4`; (2) Werte ≤ 30,69 ändern die Skala nicht (Untergrenze), sie filtern nur die Hauptserie. Zusätzlich belegt: Auf dem Ladeweg mit stale `P104`-Cache folgt die Achse dem alten Cache, nicht einem per Datei-Edit geänderten `E4`.
- **Architecture:** Unverändert: `_axis_bounds`-Hilfsserie (P/Q) mit automatischer Achse ohne feste Min/Max; Steuerzellen gelb in Zeile 4.

## Work State
### Completed
- Diagnose durch `coder`-Subagenten: Fälle A (E4=10), B (100), C (5) mit Cache-Neuberechnung, Zusatzproben D/E (stale Caches), UNO-Live-Edit (Fall F). Originaldatei dabei unverändert (Hash gleich).
- Hinweistexte in `automation/refresh_workbook.py` geschärft: K4 nennt Zeile 4 (gelb) und die Untergrenze; Untertitel A3 mit `E4 (Zeile 4)`; Diagramm-Fußnote mit dynamischem Wert aus `pareto_records` (aktuell 30,69, Fallback ohne Pareto-Punkte). Keine Testanpassung nötig.
- Offline-Refresh: `…_aktualisiert_20261214_v4.xlsx` (681.811 Byte), Backup `.backup_20261214_v3.xlsx`; gleiche Snapshots wie `_v3` (unverändert), `E4` weiterhin 10, 6× `JA` + 1× `JA (Free)`.
- `.gitignore`: `staging/` ergänzt (Arbeitsbereichskonvention; Testkopien erschienen sonst als untracked).
- Doku: `automation/memory.md` (Nachtrag Achsensteuerung), `CHANGELOG.md` (`achse`-Bullet), `PLANUNG.md` Abschnitt 9, `PROJECT_MANIFEST.md`.
### Active
- Commit-Vorschlag liegt beim Nutzer; kein Commit, kein Push.
### Blocked
- (keine)

## Next Move
1. Freigabe für die Commit-Gruppen abwarten: `.gitignore`, Code (Hinweistexte), Daten (`_v4` + Backup), Doku.
2. `_v2`/`_v3`-Zwischenfassungen des 14.12. bleiben vorerst unversionierte bzw. versionierte Historie; Archivierung nur auf Anweisung.

## Relevant Files
- `automation/refresh_workbook.py`: Hinweistexte K4/A3/Fußnote (Zeilen um 920, 960, 1117).
- `workbook/…_aktualisiert_20261214_v4.xlsx`, `.backup_20261214_v3.xlsx`.
- `.gitignore`, `automation/memory.md`, `CHANGELOG.md`, `PLANUNG.md`, `PROJECT_MANIFEST.md`, `COMPACTIONS.md`.
- Testartefakte (gitignored): `staging/e4test/`, `review/render_e4test/`.

## Important Context
- Branch `main`, HEAD `ee5570a`, kein Remote; Submodul `external/benchmarks` (`m`) unberührt.
- `staging/` war in diesem Repo nicht gitignoriert (anders als die Arbeitsbereichskonvention vermuten lässt) — jetzt eingetragen.
- Die Hauptsitzung kann keine Bilder empfangen; Diagnose lief über Subagenten mit Text-/Bild-Input (UNO-Test ohne GUI).
- Prüfstand: Ruff grün, 71 pytest-Tests grün, Manifest 26/26, `git diff --check` sauber.
