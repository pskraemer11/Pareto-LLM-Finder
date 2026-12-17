## Betriebspolicy-Stand 17.12.2026 (maßgeblich vor älteren Abschnitten)

Abweichende Regeln in den folgenden historischen Abschnitten sind hiermit überholt. Maßgeblich sind `AGENTS.md`, `skills/monthly-price-benchmark-workbook/SKILL.md`, `skills/monthly-price-benchmark-workbook/references/policy.md` und `automation/monthly-prompt.md`; Entscheidungen stehen in `PLANUNG.md` §10/§11 und `docs/adr/`.

- **Turnus:** Wöchentlich montags 14:00 Uhr Ortszeit über die Windows-Aufgabe `Monatlicher Benchmark-Abgleich (OpenCode)` (Name unverändert; Neu-Registrierung per `pwsh -NoProfile -File automation\register_monthly_task.ps1`). `tools/check_monthly_run_status.py` wertet die Kalenderwoche (Montag–Sonntag, letzter fälliger Montag 14:00 Uhr Ortszeit) aus und liefert `expected_run_at`, `expected_week`, `expected_week_start`, `expected_week_end`. Eine Laufdatei braucht einen gültigen, nicht in der Zukunft liegenden Zeitstempel ab dem fälligen Termin; ihr `status` ist der Prozessstatus (`process_status`), der fachliche Laufstatus (`run_status`) kommt aus dem Memory-Eintrag mit derselben Lauf-ID (`run_id`; nur zeilenverankerte `Status:`-Felder: `FAILED` → `failed`, `SUCCESS`/`PARTIAL_SUCCESS`/`NO_UPDATE` → `completed`, sonst `unknown`; `FAILED` überdeckt einen `completed`-Prozessrecord). Memory-Einträge brauchen Datum und Uhrzeit (Montag ab 14:00, nicht in der Zukunft); ein Montagseintrag ohne Uhrzeit ergibt `unknown`. Frühere Wochenstände werden nicht rekonstruiert.
- **Identität und Submodul:** Die aktive Identitäts- und Matching-Logik liegt in `automation/refresh_workbook.py`; `external/benchmarks` ist ein lokaler, nicht versionierter Checkout ohne aktive Nutzung (kein Submodul mehr seit 17.12.2026). Der Refresh liest und aktualisiert es nicht; kein aktives Skript importiert es.
- **Artificial Analysis:** Einzige Benchmarkquelle ist der Intelligence Index aus dem Free-Endpunkt `https://artificialanalysis.ai/api/v2/language/models/free` (alle Seiten, Schema-/Zählprüfung, SHA-256-Nachweis). Coding- und Agentic-Indizes veröffentlicht AA nicht mehr; die Felder bleiben dauerhaft `null`. Der frühere OpenRouter-Transport `/api/v1/benchmarks` ist nicht mehr Teil des Ablaufs.
- **OpenRouter:** `/api/v1/models?max_price=2` mit `OPENROUTER_API_KEY`; kein `category`- und kein `zdr`-Filter (Safe Data Retention ist Kontoeinstellung, kein Katalogparameter). `max_price` begrenzt den Prompt-/Inputpreis, nicht den Outputpreis.
- **Lokale LM-Studio-Inventur:** Getrennte Inventur über `pwsh -NoProfile -File automation\list-models.ps1` (manueller Schritt, nicht Teil des Wochenprompts; Ausgaben in `-ModelsRoot` außerhalb des Projektordners); der Refresh liest die Inventurdateien nicht und lässt den lokalen Bereich `not updated`.
- **Prüfungen und Hooks:** `python -m ruff check .`, `python -m ruff format --check .`, `python -m pyright`, `python -m pytest -q`, `python scripts/check_text_hygiene.py`, `python tools/check_manifest_hashes.py`. Die versionierten Hooks (`.githooks/`) und die CI (`.github/workflows/`) blockieren bei Ruff-Befunden, Format-/Typfehlern, Testfehlern, CRLF/BOM und einer abweichenden SHA-256-Tabelle in `PROJECT_MANIFEST.md`; aktualisieren mit `python tools/check_manifest_hashes.py --update`. `pre-commit` prüft die Tabelle und die Geheimnis-Muster gegen den Git-Index (`--staged` bzw. Index-Blobs); die Hook-Einstiege sind im Index ausführbar (100755). gitleaks läuft ohne Ausnahmenliste (`.gitleaksignore` entfernt; `docs/adr/0003`).
- **Review-Helfer:** `skills/monthly-price-benchmark-workbook/scripts/review_workbook.py` (Version 1.2) prüft die AA-Intelligence-only-Tabelle (Pflichtspalten, verbotene Altblätter/Spalten, Pareto-Werte/Fills, Abruf-Frische, Formelfehler, Snapshot-/Inventurmarker); der Wochenprompt ruft ihn auf und nennt Verdikt und Befunde im Laufbericht.
- **Commit-Regel:** Läufe committen nicht; die Prüfschritte in `automation/monthly-prompt.md` und die Skill-Anweisung verlangen keinen Commit mehr, die Änderungen bleiben zur Prüfung durch den Nutzer unversioniert. Commit und Push nur auf ausdrückliche Anweisung.
- **Laufeintrag-Format:** Überschrift mit Laufdatum und Uhrzeit (`## Workbook-Refresh JJJJ-MM-TT HH:MM Europe/Berlin`), Zeile `- Lauf-ID: <Lauf-ID>` (Headless-Lauf: Lauf-ID aus der ersten Zeile des Auftrags; manuell: `manuell`) und Zeile `- Status: <SUCCESS|PARTIAL_SUCCESS|NO_UPDATE|FAILED>`; `tools/check_monthly_run_status.py` verknüpft Wrapper-Record und Memory-Eintrag über die Lauf-ID. Ein Memory-Eintrag am Fälligkeitstag (Montag) ohne Uhrzeit oder mit Uhrzeit vor 14:00 belegt keinen Lauf nach dem Termin; zukünftige Einträge zählen nicht.

Lauf 2026-09-01 11:50 Europe/Berlin

- Arbeitsmappe aktualisiert: `$HOME\Documents\Computer+Handy\AI-Grundsatz_u_Prompting\Preise (Online)\Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx`
- Backup erstellt: `Preisvergleich OpenCode Go+Zen, Marktplätze.backup_20260901_114914.xlsx`
- OpenCode Go/Zen Preise und Modell-/Quellenhinweise auf Stand 01.09.2026 gebracht; offizielle Quellen: https://opencode.ai/docs/de/go/ und https://opencode.ai/docs/zen/.
- AA öffentliche Evaluationsseiten verwendet: livecodebench, scicode, terminalbench-v2-1, ifbench, math-500. Nur exakte aktuell sichtbare Modell-/Effort-Treffer übernommen;
   übrige alte Benchmarkwerte in Go/Zen als unverified markiert.
- Bestätigte AA-Treffer: MiniMax M3 Terminal 65.1685 / IFBench 82.8571; Nemotron 3 Ultra Terminal 53.9326 / IFBench 81.36; DeepSeek V4 Pro Terminal 78.6517;
   GPT 5.6 Luna Terminal 80.8989; GPT 5.6 Terra Terminal 88.0150; Kimi K3 Terminal 85.0187.
- Bestehenden Formeldefekt Vergleich Marktplätze!F17 korrigiert; fehlende Go-F23-Formel ergänzt; Zen-Gewichtssummen für komplett leere Preiszeilen bleiben leer statt 0.
- QA: openpyxl reopen, ZIP testzip, Formel-Fehlertoken-Scan und LibreOffice PDF/PNG-Sichtprüfung bestanden. PDF liegt temporär unter `$HOME\AppData\Local\Temp\opencode_workbook_qa`.
- Empire-Routingpolitik geprüft: exakte Identitäts-Joins, getrennte Preis-/Benchmark-Evidenz, Quellenfrische/Status, keine Fuzzy-Fallbacks; API-Schlüssel nicht gelesen oder ausgegeben.
   Andere Marketplace-Preiszeilen behalten ihren letzten dokumentierten Stand und sind explizit als nicht automatisch aktuell bestätigt vermerkt.

## Aktualisierter Auftrag ab 30.09.2026

Auftrag aktualisiert: 2026-09-30 18:39:49 Europe/Berlin; OpenRouter ergänzt im selben Lauf.

Arbeite regelmäßig im kanonischen Projektordner `$HOME\Python-Projekte\automatisierter Benchmark-Abgleich` an der jeweils neuesten datierten Arbeitskopie in `workbook\`.
Der Lauf schreibt ausschließlich in diesen Projektordner - Arbeitskopie unter `workbook\`, Snapshots unter `data\`, Reviewberichte unter `review\` und die Automation-Memory.
Eine Veröffentlichung nach außen findet nicht statt; kein Zugriff auf das Benutzerverzeichnis `Documents`. Ziel ist eine gemeinsame, quellenbasierte Übersicht aus:

1. extern gerouteten Modellen, insbesondere OpenRouter und anderen dokumentierten Marktplätzen, mit Schwerpunkt auf Modellen bis zu mittlerer Größe/Preisklasse und
    auf der Pareto-Grenze aus Artificial-Analysis-Intelligence, Agentic Coding und Kosten je Aufgabe;
2. den tatsächlich lokal in LM Studio installierten generativen Text-, Chat-, Coding- und Agentic-Modellen als Basismodellbestand.

### Externe Modelle und Artificial Analysis

- Artificial Analysis bevorzugt über die offizielle JSON-API aktualisieren, nicht durch Scraping der Webansicht. Dokumentation: https://artificialanalysis.ai/data-api/docs#getLanguageModelsFree.
- Den API-Key ausschließlich aus der Umgebungsvariable `ARTIFICIAL_ANALYSIS_API_KEY` beziehen. Nie ausgeben, loggen, in die Arbeitsmappe schreiben oder in Snapshot-/Zwischendateien speichern.
- Die lokale Referenzdatei im Projekt ist `$HOME\Python-Projekte\automatisierter Benchmark-Abgleich\data\artificial-analysis-models-20261103.json` (Vollabruf vom 03.11.2026);
   vor jeder Verwendung Aktualität, Struktur, Abrufzeit und Herkunft prüfen. Bei einer neueren API-Antwort die aktuelle Antwort verwenden und die URL/Abrufzeit dokumentieren.
- Die AA-Daten als Primärquelle für Modellidentität, Intelligence-/Coding-/Agentic-Indizes, verfügbare Evaluationen und – sofern geliefert – Kosten-/Preisfelder verwenden.
   `null`, fehlende oder nicht gemessene Werte bleiben leer bzw. `unverified`, niemals 0.
- Anbieterpreise separat aus den jeweiligen offiziellen Preis-/Modellendpunkten oder Herstellerdokumentationen erfassen. Preisquelle und AA-Benchmarkquelle nicht vermischen.
- Die Preis-/Benchmark-Grain bleibt die exakte Modellidentität: `Publisher/Modellname@Quantisierung` für lokale Modelle und die exakte Provider-/Modellvariante für externe Modelle.
   Release-, Reasoning-, Kontext- und Free-/Paid-Varianten getrennt halten; kein Fuzzy-Fallback auf ähnliche Modelle.
- Die Pareto-Auswahl auf einem transparent dokumentierten Kosten-je-Aufgabe-Proxy durchführen. Tokenpreise, Tokenannahmen und AA-offizielle Taskkosten klar trennen;
   die verwendete Formel, Einheiten, Datum und Ausschlussgründe in der Arbeitsmappe festhalten.

### OpenRouter als externe Preis- und Modellquelle

- OpenRouter neben OpenCode Zen ausdrücklich als externe Preis-/Modellquelle erfassen. Die Preise der ausgewählten OpenRouter-Modelle müssen in derselben Excel-Arbeitsmappe
   neben den Zen-Preisen stehen, mit eigenem Anbieter-, Modell-ID-, Abrufzeit- und Evidenzstatusfeld.
- OpenRouter-Rankings, Workspace-Tools und die OpenRouter-Benchmark-API dürfen als Dokumentations-/Diagnosequellen verlinkt bleiben, ihre Benchmark-Scores/Indices werden
   im aktiven Workbook jedoch nicht übernommen.
- OpenRouter-Preise ausschließlich aus aktuellen offiziellen OpenRouter-Modell-/Preisangaben oder dokumentierten API-Endpunkten übernehmen.
   Input, Output, Cached Read und Cached Write getrennt erfassen; fehlende Komponenten bleiben leer bzw. `unverified`, nicht 0.
- OpenRouter-Modellidentitäten werden für den Join mit AA aus normalisiertem Basisnamen, Version, Annex und Reasoning-Effort gebildet; der Provider dient als Tie-Breaker.
   Keine unsichere Preis- oder Benchmarkvererbung.
- Die OpenRouter-Preiswerte gemeinsam mit Zen in der Kosten-je-Aufgabe-Berechnung verwenden, aber Providerpreise, Währung, Tokenannahmen und Free-/Paid-Status getrennt halten.

### Lokale LM-Studio-Modelle

- Für den lokalen Bestand die Projektkopie `$HOME\Python-Projekte\automatisierter Benchmark-Abgleich\docs\Skill - LLM-Benchmark von LM-Studio Modellen.md` befolgen;
   die Projektlogik im Gitsubmodul `external\benchmarks\src\` (gepinnter Stand des Benchmarks-Projekts, Quelle `../Benchmarks`) bleibt maßgeblich.
   *(überholt seit 17.12.2026: aktive Identitäts- und Matching-Logik in `automation/refresh_workbook.py`; `external/benchmarks` optional ohne aktive Nutzung, siehe Betriebspolicy-Stand oben.)*
- Den dort beschriebenen Modellbestand scannen, OCR-, Embedding-, `mmproj*.gguf`-, MTP-, DSpark- und DFlash/Drafter-Hilfsmodelle ausschließen und nur eine positive Liste generativer Modelle übernehmen.
- Jedes lokale Modell eindeutig als `Publisher/Modellname@Quantisierung` erfassen und zusätzlich GGUF-Größe, Kontextlänge sowie – sofern vorhanden – relevante Runtime-/Benchmark-Metadaten dokumentieren.
- Die Basismodellfamilie aus LM-Studio-Bezeichnung, Dateipfad, Tags und Modellmetadaten ableiten. Quantisierte Modelle nicht als eigene unabhängige Qualitätsmessung ausgeben,
   wenn nur das Basismodell gemessen wurde.
- Wenn ein quantisiertes Modell keinen eigenen AA-Wert hat, darf ein exakt zugeordnetes Basismodell-Ergebnis als `Score [Base Model]` übernommen werden.
   Die Zuordnung, Quelle und Unsicherheit sichtbar kennzeichnen.
- Für lokale Modelle keine externen Preise erfinden: Preisfelder bleiben leer oder `not applicable`; lokale Benchmarkwerte und lokale Laufmessungen getrennt von externen Providerwerten halten.

### Hugging-Face-Fallback

- Für Modelle ohne passenden Artificial-Analysis-Wert die im vorgenannten LM-Studio-Skill beschriebene Hugging-Face-MCP-Schnittstelle und erforderlichenfalls die
   LMArena/Hugging-Face-Leaderboard-Daten nutzen.
- Hugging Face nur als gekennzeichnete Ergänzung/Fallback verwenden, nicht als stillen Ersatz für einen AA-Wert. Benchmarkname, Version, Modell-ID, Basismodellbezug, Datum und Metrik speichern.
- Ähnliche Modellnamen, Familienmittelwerte oder nicht belastbar zuordenbare Leaderboardwerte nicht übertragen; stattdessen `unverified` und einen kurzen Ausschlussgrund setzen.

### Zusammenführung, Arbeitsmappe und Qualitätssicherung

- Externe Pareto-Kandidaten und lokale Basismodelle in der vorhandenen Struktur zusammenführen, ohne das Layout unnötig zu verändern.
   Externe und lokale Datenbereiche, Quellen, Status und abgeleitete Werte getrennt halten.
- Die Kategorien Coding, Agentic Coding, Agentic Instruction Following und Mathematics getrennt ausweisen.
   Fehlende Kategorien nicht als 0 in Mittelwerte oder Rankings einrechnen; vorhandene Gewichte nur nach dokumentierter Renormalisierung verwenden.
- Vor Änderungen ein Backup erstellen. Nach der Aktualisierung Workbook-Reopen, Zelltypen/Formeln, Formel-Fehlertoken, Quellen-/Abrufmetadaten und ZIP-Integrität prüfen;
   anschließend LibreOffice-Render/PDF/PNG visuell kontrollieren.
- Danach die Empire-Routingpolitik gegen den neuen Datenstand prüfen: exakte Identitäts-Joins, getrennte Preis-/Benchmark-Evidenz, Quellenfrische, Status-/Ausschlussgründe,
   keine Fuzzy-Fallbacks und keine Vermischung von Empire-Cache-/Providerdaten mit der AA-API-Primärquelle.
- Im Laufbericht Änderungen, Quellen, Datenstand, Pareto-/Kostenmethode, lokale Scanabdeckung, Fallbacks, Unsicherheiten, nicht aktualisierte Bereiche und den Backup-Pfad zusammenfassen.
   Niemals API-Schlüssel oder personenbezogene Daten ausgeben.

## Produktionsreife Präzisierung ab 30.09.2026

Die folgenden Regeln konkretisieren und, bei Widersprüchen, überschreiben die allgemeineren Regeln des aktualisierten Auftrags.
Der Lauf ist **gestuft fail-closed** (Turnus seit 17.12.2026 wöchentlich; früherer monatlicher Turnus überholt): Sicherheits-, Integritäts- und neue Identitäts-/Formelfehler blockieren den Gesamt-Lauf;
Ausfälle einzelner Datenquellen blockieren nur den betroffenen Bereich; einzelne unvollständige Modelle werden aus der betroffenen Auswertung ausgeschlossen.
Die bestehende Arbeitsmappe bleibt bei einem Gesamt-Lauf-Blocker unverändert.

### 1. Artificial-Analysis-Ingestion

- Für den Free-Tier ist ausschließlich der dokumentierte Endpunkt `https://artificialanalysis.ai/api/v2/language/models/free` die primäre API-Quelle.
    Den API-Key ausschließlich aus `ARTIFICIAL_ANALYSIS_API_KEY` im Header `x-api-key` beziehen; nie ausgeben, loggen, persistieren oder in die Arbeitsmappe übernehmen.
    Die API-Dokumentation bleibt als Quellenlink erhalten: https://artificialanalysis.ai/data-api/docs#getLanguageModelsFree.
- **Abdeckungsänderung Artificial Analysis (03.11.2026, Nutzer bestätigt):**
    Der Free-Tier liefert aktuell 723 Datensätze, davon nur 95 mit Intelligence-Index und **keine** mit Coding- oder Agentic-Index (Indexversion 5 statt 4.3;
    der Legacy-Pfad `/api/v2/data/llms/models` wird am 04.11.2026 abgeschaltet, der Free-Endpunkt `/api/v2/language/models/free` liefert dieselben Daten).
    Die Coding- und Agentic-Kompositwerte werden deshalb über den OpenRouter-AA-Transport `https://openrouter.ai/api/v1/benchmarks?source=artificial-analysis&task_type=coding`
    beziehungsweise `...&task_type=agentic` bezogen (`benchmark_source=artificial-analysis`, `transport_source=openrouter`; am 03.11.2026 verifiziert: intelligence 41, coding 152, agentic 109 Datensätze).
    Der Transport ist ein eigener Nachweis mit eigener Provenienz und kein stiller Ersatz. Fehlen beide Quellen, bleiben die Werte vom 13.10.2026 mit ausdrücklichem Stale-Hinweis erhalten.
- Alle Seiten abrufen, bis `has_more` false ist. Vor der Verwendung prüfen: `tier`, `intelligence_index_version`, `page`, `page_size`, `total_pages`, `total_count` beziehungsweise
die tatsächlich gelieferte Gesamtzahl, eindeutige Modell-IDs sowie konsistente Schemas über alle Seiten. Eine einzelne erste Seite ist kein vollständiger Snapshot.
- Neben den normalisierten Arbeitsmappendaten einen nicht geheimen Ingestion-Nachweis führen: Quell-URL, Abrufzeit in Europe/Berlin und UTC, API-Tier, Indexversion, Seitenzahl,
   Datensatzanzahl und SHA-256 des Roh-Snapshots. Der API-Key darf weder im Roh-Snapshot noch im Hash-/Laufbericht erscheinen.
- Die lokale Referenzdatei `data\artificial-analysis-models-20261103.json` (Vollabruf des Skripts vom 03.11.2026, 723 Datensätze, Indexversion 5) ist der aktuelle
   Vergleichs- und Offline-Fallback; die Datei `data\artificial-analysis-models-30-09-2026.json` bleibt als historischer Vergleichsstand erhalten.
   Wenn die Live-Antwort neuer und vollständig ist, hat sie Vorrang. Abweichungen, fehlende Seiten und veraltete lokale Zeilen im Laufbericht ausweisen.
- `null`, fehlende oder nicht gemessene Werte bleiben leer beziehungsweise `unverified`; sie werden weder in `0` umgewandelt noch als fehlender Benchmark in einen Mittelwert eingerechnet.

### 2. Benchmark-Konformität und Priorität

- Artificial Analysis liefert zunächst drei priorisierte Gruppen: **Intelligence Index**, **Coding Index** und **Agentic Index**. Diese Gruppen sind zusammengesetzte Komposit-Indizes.
   Sie sind die primären Vergleichswerte und haben bei Konflikten, Überschneidungen oder unvollständiger Abdeckung Vorrang vor einzelnen Tests aus OpenRouter, Hugging Face oder anderen Quellen.
   *(überholt seit 17.12.2026: aktiv nur Intelligence Index; Coding und Agentic veröffentlicht AA nicht mehr und bleiben `null`, siehe Betriebspolicy-Stand oben.)*
- Die AA-Gruppen dürfen nicht durch einen einzelnen Test ersetzt oder aus einzelnen Fremdtests nachgebildet werden. Einzeltests dürfen nur als ergänzende, separat beschriftete Evidenz erscheinen.
- Knowledge-Indizes werden für diese Arbeitsmappe grundsätzlich nicht erhoben, nicht gewichtet und nicht für die Pareto-Auswahl verwendet.
- Für die getrennte Mathematik-Evidenz bevorzugen, sofern mit exakter Modellidentität und aktueller Version verfügbar: `MATH-500`, `AIME 2025`, `AIME 2026` und bedingt `GPQA Diamond`.
   Unterschiedliche AIME-Jahrgänge exakt getrennt halten; wenn eine Quelle nur `AIME 2024/2025` anbietet, diese Quellenbezeichnung unverändert übernehmen und
   nicht in `AIME 2025` oder `AIME 2026` umbenennen.
- `GSM8K` und vergleichbare einfache Mathematiktests nicht in die entscheidende Mathematikwertung oder Pareto-Auswahl aufnehmen.
   Sie dürfen höchstens als historische Zusatzinformation mit dem Status `supplementary`, niemals als Ersatz für MATH-500 oder AIME, erscheinen.
- Die Spalten beziehungsweise Kategorien `Coding`, `Agentic Coding`, `Agentic Instruction Following` und `Mathematics` getrennt führen.
   Fehlende Kategorien werden nicht mit null bewertet. Eine mathematische Einzelmetrik darf die AA-Kompositgruppe nicht überschreiben.

### 3. Lokaler LM-Studio-Bestand

- Berücksichtigt werden ausschließlich selbständige Hauptmodelle, keine Neben- oder Supportdateien. Es gibt keine zusätzliche, handgepflegte Ausschlusslogik:
   Für die Aufnahme ist die bestehende Projektlogik im Gitsubmodul `external\benchmarks\src\benchmark_config.py` maßgeblich, insbesondere `is_registry_candidate`, `is_support_file` und
   `is_support_model_record` sowie deren `BLACKLIST`/`EXCLUDE_KEYWORDS`.
   *(überholt seit 17.12.2026: die aktive Logik liegt in `automation/refresh_workbook.py`; `external/benchmarks` ist optionales Submodul ohne aktive Nutzung, siehe Betriebspolicy-Stand oben.)*
- Alle nicht blackgelisteten, selbständigen Hauptmodelle aufnehmen, auch wenn sie nicht in einer bevorzugten Benchmarkfamilie liegen.
   Keine zusätzlichen manuellen Ausschlüsse aufgrund von Größe, Vision-Fähigkeit, Modellname oder vermuteter Eignung erfinden. Supportdateien wie `mmproj`,
   DFlash/DSpark-Sidecars, MTP-Supportdateien und IMatrix-Artefakte bleiben aufgrund der Projektlogik ausgeschlossen;
   ein selbständiges Hauptmodell darf dadurch nicht versehentlich ausgeschlossen werden.
- `model-list.json` und `gguf-liste.txt` beide scannen und in einem Reconciliation-Bericht abgleichen; beide Dateien erzeugt `automation\list-models.ps1`
   (kanonische Fundstelle im Projektordner; Ausgabe in `D:\LLM-Modelle\Llama-GGUF`).
- Gitsubmodul 2026-11-03: Die gemeinsame Identitaets- und Inventarlogik kommt aus dem Gitsubmodul `external\benchmarks` (Quelle `../Benchmarks`, gepinnter Commit, flacher Klon).
   Nach jedem Commit auf `main` im Benchmarks-Projekt hebt dessen `post-commit`-Hook den Pointer hier automatisch an - die Bring-Schuld liegt beim Benchmarks-Projekt, das Verbraucherprojekt muss nichts selbst nachziehen. Der Monatslauf aktualisiert den Pointer vor dem Laufbeginn mit `git -c protocol.file.allow=always submodule update --remote external/benchmarks`. Nicht Teil des Submoduls ist `data/model_registry.yaml`, weil die Datei konkrete Nutzerpfade enthaelt und vom Privacy-Gate nicht versioniert werden darf; sie wird zur Laufzeit optional aus dem Benchmarks-Projekt gelesen, sonst greift der Quantisierungs-Fallback.
   *(überholt seit 17.12.2026: `external/benchmarks` ist gepinntes, optionales Submodul ohne aktive Nutzung; die aktive Logik liegt in `automation/refresh_workbook.py`; der Wochenlauf aktualisiert den Pointer nicht und liest `model_registry.yaml` nicht, siehe Betriebspolicy-Stand oben.)*
- **Inventur über das Pfadskript (03.11.2026):**
   Die lokalen Modelllisten erzeugt `pwsh -NoProfile -File automation\list-models.ps1` (kanonische Fundstelle im Projektordner, versioniert;
   die Ausgaben entstehen weiterhin in `D:\LLM-Modelle\Llama-GGUF`).
   Das Skript schreibt `gguf-liste.txt` (Dateisystem-Scan), `model-list.json` (Quelle `lms` aus `lms ls --json`, sonst `api` über `http://localhost:1234/api/v1/models`
   mit `LM_API_TOKEN` aus der User-Umgebung, sonst `derived-from-filesystem`) und `artificial-analysis-models.json` (vollständiger Free-Tier-Datensatz aller Seiten).
   Die Quelle der Modellliste ist im Laufbericht auszuweisen. **Voraussetzung `llmster`-Daemon:** Die Modellliste per `lms ls --json` setzt einen laufenden `llmster`-Daemon voraus.
   Die Anmeldeaufgabe `LLMStudio Daemon (llmster)` startet **nicht** eine versionsgebundene `llmster.exe`, sondern das Skript `automation\start_llmster_daemon.ps1`.
   Dieses sucht bei jedem Start die hoechste installierte Version unter `~\.lmstudio\llmster\<Version>\llmster.exe` und startet sie
   - **dadurch ueberlebt der Autostart jedes llmster-Update**.
   Den Versionswechsel selbst nimmt die LM-Studio-Anwendung vor (sie legt das Update in `~\.lmstudio\llmster\bootstrap-staging` ab);
   das Startskript wendet bewusst kein Update an, weil `llmster bootstrap` dabei die GUI-Anwendung startet.

**Entweder GUI oder Daemon:**
   Beide koennen nicht gleichzeitig laufen. Laeuft die LM-Studio-Anwendung, uebernimmt sie den Daemon; das Startskript startet dann nichts und die Modellliste
   kommt ueber die API oder die CLI der Anwendung.
   Startet der Nutzer die Anwendung waehrend der Daemon laeuft, fragt LM Studio, ob der Daemon beendet werden soll - das ist erwartet und kein Fehler.
   Nach dem Beenden der Anwendung startet der Daemon **nicht** von selbst; er startet beim naechsten Anmelden oder beim naechsten Inventurlauf, der das Startskript aufruft.
   Die ältere Aufgabe `LMStudioDaemon` zeigte auf die gelöschte Version `0.0.12-1` und endete bei jeder Anmeldung mit `0x80070002` (Datei nicht gefunden);
   sie wurde am 03.11.2026 vom Nutzer entfernt. Es läuft damit genau ein Daemon.
**Ohne Daemon** (und ohne laufende GUI) liefern weder `lms` noch die API Daten - das Skript fällt dann auf `derived-from-filesystem` zurück und weist die Quelle aus.
**Kompatibilität `lms` ↔ `llmster` (03.11.2026 gemessen):**
   `~\.lmstudio\bin\lms.exe` (29.10.2026, CLI der installierten App) arbeitet mit dem Daemon 0.0.25 in Sekunden;
   `~\.lmstudio\llmster\0.0.25-1\.bundle\lms.exe` (06.10.2026, der PATH-Eintrag) läuft in einen Timeout - gegen den Daemon wie gegen die laufende App;
   die `lms.exe` aus Bionic gehört zu einer anderen Anwendung. Das Skript verwendet deshalb ausschließlich das Binary der installierten App und nie den PATH-Eintrag.
**Pfade:** `lms` liefert Pfade relativ zum Modellwurzelverzeichnis; das Skript ergänzt `pathAbsolute` (aufgelöst gegen `D:\LLM-Modelle\Llama-GGUF`).
   Ist LM Studio nicht gestartet (kein Prozess, Port 1234 ohne Listener), liefern weder `lms ls --json` noch die API Daten;
   das Skript faellt dann auf `derived-from-filesystem` zurueck (72 Dateieintraege statt der 48 indexierten Modelle) und der Laufbericht weist die Quelle aus.

**Abstimmung (03.11.2026, LM Studio laeuft):** 72 GGUF-Dateien gegen 48 LM-Studio-Modelle; 31 Dateien ohne LM-Studio-Eintrag, davon 25 Sidecars
   (mmproj/dflash/mtp/dspark/imatrix, durch die Projektlogik ausgeschlossen) und 6 Hauptmodelle, die LM Studio nicht indexiert
   (Bonsai-27B-Q1_0, Codestral-22B-v0.1-IQ4_XS, GLM-4.6V-Flash-Q6_K, olmOCR-2-7B-1025, Qwen3-VL-4B-Instruct, Qwen3-VL-Reranker-2B).

**Lokale Inventurpfade (korrigiert 03.11.2026):**
   Die Inventurdateien liegen unter `D:\LLM-Modelle\Llama-GGUF\model-list.json` (JSON aus `lms ls --json`) und `D:\LLM-Modelle\Llama-GGUF\gguf-liste.txt` (71 GGUF-Pfade, Stand 30.10.2026).
   Der im Statusblatt vom 13.10.2026 dokumentierte Pfad `D:\LLM-Modelle\models\...` existiert nicht und war die Fehlerquelle des Status `not updated`.
   Die lokale LM-Studio-API `http://localhost:1234/api/v1/models` antwortet ohne konfigurierten API-Key mit HTTP 401 Unauthorized; sie ist eine optionale Zusatzquelle und
   kein Lauf-Gate - die beiden Dateien sind die maßgebliche Inventur.
   Beide Dateien sind vor dem Scan auf Aktualität und Vollständigkeit zu prüfen: `model-list.json` enthielt am 03.11.2026 nur einen Eintrag (Embedding-Modell),
   während `gguf-liste.txt` 71 Dateien nennt - dieses Verhältnis ist im Reconciliation-Bericht auszuweisen, nicht zu verschweigen.
   Für jeden Eintrag den Status `main_model`, `support_file`, `blacklisted`, `inventory_only`, `gguf_only` oder `matched` führen.
   Counts vor und nach dem Join sowie nicht zuordenbare Einträge ausweisen.

**Kanonische Identität als vollständiges Tripel `Publisher/Modellname@Quantisierung` bilden**.
   Die Funktionen und Semantik aus `external\benchmarks\src\model_identity.py` verwenden, insbesondere `build_model_identity`, `decompose_model_identity`, `canonicalize_source_identity`,
   `same_model_identity` und für fail-closed Auflösung `resolve_registry_match`. Normalisierung ist kein Beweis für Identität; unsichere oder mehrdeutige Joins bleiben `unverified`.
- GGUF-Größe, Kontextlänge, Format, Quantisierung, Pfad, LM-Studio-Modellschlüssel, Basismodellbezug und Scanzeit dokumentieren.
   Ein Base-Model-Score darf nur als `Score [Base Model]` erscheinen, wenn die Base-Model-Zuordnung exakt und nachvollziehbar ist.
- Für lokale Modelle keine Providerpreise oder künstlichen Kostenwerte eintragen. Preisstatus ist `not applicable`; lokale Laufzeitmessungen und externe Benchmark-/Preiswerte bleiben getrennte Evidenz.

### 4. OpenRouter-Ingestion

- Für die Preis-/Modell-API genau `https://openrouter.ai/api/v1/models?category=programming&max_price=1&zdr=true` mit `OPENROUTER_API_KEY` verwenden. `category=programming`
   begrenzt auf diese Modellkategorie, `max_price=1` auf einen maximalen Prompt-/Inputpreis von 1 USD je 1 Mio. Tokens und `zdr=true` auf Modelle mit Zero-Data-Retention-Endpunkten.
   Die vom Nutzer zusätzlich gesetzten OpenRouter-Guardrails bleiben eine getrennte Kontoschutzschicht; sie ersetzen diese expliziten Query-Filter nicht.
   Ein Management-Key ist für den aktiven Workbook-Refresh nicht erforderlich, weil OpenRouter-Benchmarkwerte bewusst nicht übernommen werden.
   Wird der optionale Transportfallback doch genutzt, akzeptiert `https://openrouter.ai/api/v1/benchmarks` auch den normalen `OPENROUTER_API_KEY`
   (am 03.11.2026 mit HTTP 200 fuer intelligence, coding und agentic verifiziert); ein eigener Management-Key ist damit optional.
   Schlüssel nur im jeweiligen Request einsetzen; niemals ausgeben, loggen oder persistieren.
   *(überholt seit 17.12.2026: aktiv ist `/api/v1/models?max_price=2` ohne `category`/`zdr`; der OpenRouter-Transportfallback ist nicht mehr Teil des Ablaufs, siehe Betriebspolicy-Stand oben.)*
- Aktuelle Providerpreise primär über den gefilterten OpenRouter-Katalog erfassen. Input, Output, Cached Read und Cached Write getrennt speichern, inklusive Einheit,
   Währung, Provider, exakter OpenRouter-Modell-ID, Modellvariante, Free-/Paid-Status, Abrufzeit und Evidenzstatus.
   `max_price` ist ausdrücklich kein Outputpreis-Limit; Outputkosten weiterhin aus dem gelieferten Modellpreisfeld erfassen.
   Preiswerte `-1` oder andere Router-Sentinels sind keine negativen Preise; sie werden als `not applicable` beziehungsweise `unverified` markiert.
- Der OpenRouter-Filter schränkt nur den Preis-/Modellkatalog ein. Die AA-Benchmarkquelle bleibt vollständig; AA-only-Zeilen ohne passenden, durch den Filter gelieferten OpenRouter-Preis
   bleiben sichtbar und dürfen nicht stillschweigend entfernt oder mit Preisen ähnlicher Modelle ergänzt werden.
- OpenRouter-Benchmarkwerte aus `/api/v1/benchmarks`, Rankings und Workspace-Tools bleiben im aktiven Workbook unberücksichtigt.
   Die Benchmarkspalten werden ausschließlich aus der direkten AA-Free-API befüllt; ein Ausfall der OpenRouter-Benchmark-API ist für diesen vereinfachten Workflow daher kein Lauf-Gate.
- OpenRouter-Modelle nur über exakte Modell-ID und exakte Variante zusammenführen. Provider-Routing, Auto-Router und unterschiedliche Reasoning-/Effort-Varianten getrennt halten.
   Kein Fuzzy-Matching und kein Übertragen eines Scores von einem ähnlichen Modell.

### 5. Hugging-Face-Fallback

- Hugging Face beziehungsweise das Open LLM Leaderboard v2 nur für Modelle ohne passenden AA-Wert oder ohne passende AA-Kompositgruppe verwenden.
   Ein HF-Wert darf nie einen vorhandenen AA-Intelligence-, AA-Coding- oder AA-Agentic-Index ersetzen.
- Für Mathematik aus dem Open LLM Leaderboard v2 ausdrücklich das **MATH Level 5 Subset** verwenden, nicht das gesamte zu leichte MATH-Dataset.
    Dataset-/Leaderboard-Version, Modell-ID, Base-Model-Bezug, Datum und Metrik speichern.
- AIME- oder Reasoning-Community-Spaces dürfen ergänzende Evidenz liefern, müssen aber als HF-/Community-Quelle gekennzeichnet werden.
   Nicht belastbar zuordenbare Leaderboardwerte, Familienmittelwerte und ähnliche Modellnamen bleiben `unverified`.

### 6. Arbeitsmappe, Kosten je Aufgabe und Pareto-Auswahl

- Die bestehenden Go-/Zen- und Marktplatzblätter erhalten ihre bisherige Struktur.
   Zusätzlich müssen die Daten in eindeutig getrennten Tabellen oder stabilen Zusatzblättern für `AA`, `OpenRouter`, `LM Studio`, `Benchmark-Provenienz` und `Pareto-Auswahl` nachvollziehbar bleiben.
   Jede Zeile enthält mindestens Quelle, Anbieter, exakte Modell-ID, kanonische Identität, Abruf-/As-of-Zeit, Benchmarkversion, Status und Ausschlussgrund.
- Preiswerte zuerst in eine einheitliche Einheit und Währung normalisieren; die Originaleinheit bleibt als Provenienz erhalten.
   Eine fehlende Preis-Komponente bleibt leer beziehungsweise `unverified`, niemals null.
- Die Kosten je Aufgabe werden ausschließlich aus expliziten, konfigurierten Taskprofilen berechnet:
   `input_tokens * input_price + output_tokens * output_price + cache_read_tokens * cache_read_price + cache_write_tokens * cache_write_price`.
   Tokenannahmen, Preiseinheit, Währung, Taskprofil, Datum und Rundung in der Arbeitsmappe dokumentieren.
   Keine undokumentierten Konstanten wie 79.3 oder 109 verwenden.
- Für mindestens getrennte Profile `Coding` und `Agentic Coding` die Taskannahmen sichtbar machen.
   Wenn kein belastbares Taskprofil oder keine vergleichbare Preisbasis vorhanden ist, keine Kosten- oder Pareto-Rangfolge erzeugen.
- Die Pareto-Auswahl maximiert die priorisierten AA-Gruppen beziehungsweise die klar getrennten Benchmarkdimensionen und minimiert die berechneten Kosten je Aufgabe.
   Modelle mit fehlenden Primärwerten, nicht vergleichbaren Varianten oder `unverified`-Status werden nicht stillschweigend in die Frontier aufgenommen.

### 7. Laufstatus, Gate-Ebenen und Fehlerbehandlung

- Jeder Lauf endet genau mit einem Status: `SUCCESS` (alle vorgesehenen Kern- und Quellenbereiche aktuell), `PARTIAL_SUCCESS` (sichere Bereiche aktualisiert,
    mindestens ein optionaler Bereich unverändert oder veraltet), `NO_UPDATE` (keine ausreichende Primärdatenbasis für eine fachlich sinnvolle Aktualisierung)
    oder `FAILED` (Sicherheits-, Integritäts-, Backup-, Korruptions- oder neu eingeführter Formel-/Identitätsfehler).
- **Datenstand:** Jeder Lauf bildet den Stand des Laufdatums ab. Frühere Monatsstände werden nicht rekonstruiert; der ausgefallene Lauf vom 01.11.2026 gilt als nicht nachgeholt
   und wird nicht in den Folgeständen nachgebildet. Der erzeugte Datenstand ist im Laufbericht mit seinem Stichtag zu benennen.
- **Gesamt-Lauf-Gates:** Backup kann nicht erstellt werden; Zielarbeitsmappe ist nicht lesbar; ZIP-Integrität oder Reopen nach dem Schreiben scheitert;
   in geänderten Bereichen entstehen Formel-/Strukturfehler; ein Geheimnis würde in einen Snapshot, ein Log oder die Arbeitsmappe gelangen;
   ein für die Ausgabe verwendeter Modell-Join ist mehrdeutig; oder es existiert weder ein valider AA-Snapshot noch ein zulässiger Bestand für eine fachlich belastbare AA-basierte Auswahl.
   In diesen Fällen keine neue Arbeitsmappe veröffentlichen und den Status `FAILED` oder `NO_UPDATE` setzen.
- **Bereichs-Gates:** Ein fehlender API-Key, ein Authentifizierungsfehler oder ein Schema-/Abruffehler bei OpenRouter blockiert nur die OpenRouter-Aktualisierung.
   Ein nicht lesbares LM-Studio-Inventar blockiert nur die lokale Aktualisierung. Ein nicht verfügbarer Hugging-Face-Fallback blockiert nur die davon abhängigen Ergänzungswerte.
   Die übrigen sicheren Bereiche dürfen aktualisiert werden; der nicht aktualisierte Bereich bleibt unverändert und wird im Laufbericht als `stale`/`not updated` ausgewiesen.
   Der Gesamtlauf erhält dann `PARTIAL_SUCCESS`.
- **Zeilen- und Ranking-Ausschlüsse:** Fehlendes MATH-500, AIME, GPQA, Cachepreis, Benchmarkversion, Base-Model-Bezug oder eine nicht vergleichbare Provider-/Quantisierungsvariante
   blockiert nicht den Lauf. Die betroffene Zeile bleibt mit leerem Wert und `unverified`/`not comparable` erhalten, wird aber aus der betroffenen Mathematik-,
   Kosten- oder Pareto-Auswertung ausgeschlossen. Fehlende Werte werden nie als `0` behandelt.
- **Versionskontrolle:** Der kanonische Projektordner `$HOME\Python-Projekte\automatisierter Benchmark-Abgleich` ist ein eigenes Git-Repository (Branch `main`).
   Jeder abgeschlossene Lauf bindet die geänderten Artefakte ein und committet sie mit konventioneller Nachricht; vor dem Commit laufen `python -m ruff check .` und der Pre-Commit-Hook.
   Der SHA-256-Pruefnachweis im `PROJECT_MANIFEST.md` wird mit `python tools\check_manifest_hashes.py --update` aktualisiert. Ein fehlgeschlagener Commit ist eine Warnung,
   kein Lauf-Gate: Pfad, Ursache und unversionierten Stand im Laufbericht ausweisen.
- **Warnungen:** Nicht erreichbare dynamische Rankingseiten, nicht bestätigte Workspace-Tools, fehlende optionale Cachekomponenten oder
   eine nicht verfügbare LibreOffice-Renderprüfung werden als Warnung beziehungsweise `qa_pending` dokumentiert.
   Eine Renderprüfung ist für den Status `SUCCESS` erforderlich; bei rein technischer Nichtverfügbarkeit darf ein sicherer Datenstand mit `PARTIAL_SUCCESS` gespeichert werden,
   aber nicht als vollständig visuell geprüft gelten.
- Ein Quellenfehler darf niemals durch Löschen alter Werte, Nullwerte oder eine stillschweigende Fuzzy-Zuordnung verdeckt werden.
   Vorhandene Daten eines nicht aktualisierten Bereichs bleiben erhalten und erhalten ihren bisherigen beziehungsweise einen explizit aktualisierten Frische-/Statushinweis.

### 8. Qualitäts- und Sicherheitstests

- AA-Bereich: alle Seiten eingelesen, `has_more=false`, eindeutige IDs, erwartete Gesamtzahl, konsistente Indexversion und gültiges Schema.
   Ein Scheitern ist ein Bereichs- beziehungsweise Gesamt-Lauf-Gate gemäß Abschnitt 7, nicht automatisch ein vollständiger Abbruch aller unabhängigen Quellen.
- OpenRouter-Bereich: gefilterter Request mit exakt `category=programming&max_price=1&zdr=true` erfolgreich, angefragte URL und Filter im Snapshot/Provenienzfeld festgehalten,
   Modell-IDs eindeutig, Preisfelder numerisch oder ausdrücklich leer, keine unbehandelten negativen Preise, Cachekomponenten getrennt, Short-Context-Auswahl nachvollziehbar.
   `max_price` wird als Promptpreis-Grenze behandelt, nicht als Outputpreisgrenze. OpenRouter-Benchmark-API und Management-Key sind kein aktives Gate.
   *(überholt seit 17.12.2026: aktiv ist `/api/v1/models?max_price=2` ohne `category`/`zdr`; siehe Betriebspolicy-Stand oben.)*
- LM-Studio-Bereich: Blacklist-/Supportdatei-Entscheidungen aus der Projektlogik, Reconciliation-Counts, eindeutige vollständige Identitäten und keine mehrdeutigen Joins.
   Mehrdeutige einzelne Modelle werden ausgeschlossen; ein globaler Joinfehler wird zum Gesamt-Lauf-Gate.
- Benchmarkbereich: AA-Kompositwerte haben Vorrang, Knowledge-Spalten fehlen oder sind ausdrücklich out of scope, MATH-500/AIME/GPQA und HF MATH Level 5 bleiben quellen- und versionsgetrennt.
   Fehlende Einzelwerte erzeugen Ausschlüsse oder Warnungen, keinen künstlichen Nullwert.
- Workbookbereich: Backup vor Änderung; Reopen, Zelltypen/Formeln, Formel-Fehlertoken, Pflicht-Provenienz, Blank-statt-null-Regel, ZIP-Integrität und
   LibreOffice-Render-/PDF-/PNG-Kontrolle. Nur Backup-, Integritäts- und neu eingeführte Struktur-/Formelfehler blockieren den Gesamt-Lauf.
- Laufbericht: Datenstand, Quellen, Seiten-/Datensatzabdeckung, lokale Reconciliation, Fallbacks, Kostenprofil, Pareto-Methode, Laufstatus je Bereich,
   Unsicherheiten, nicht aktualisierte Bereiche und Backup-Pfad nennen. Keine Geheimnisse oder personenbezogenen Daten ausgeben.

## Review-Lauf 2026-09-30 19:10 Europe/Berlin

- Read-only-Dry-Run des aktualisierten Auftrags durchgeführt; die Arbeitsmappe blieb unverändert.
- Artificial Analysis: Der Free-Endpunkt `/api/v2/language/models/free` antwortete erfolgreich über vier Seiten mit 686 Modellen.
   Die lokale Referenzdatei enthält nur 200 Modelle der ersten Seite; 85 von 200 gemeinsamen Datensätzen wichen von der aktuellen Antwort ab.
   Der allgemeine `/api/v2/language/models`-Endpunkt war für den vorhandenen Free-Tier mit 403 gesperrt.
- OpenRouter: öffentliche Modell-API erreichbar; die bestehende `OpenRouter Free`-Tabelle ist auf 27.08.2026 datiert, enthält 17 IDs und stimmt nur bei 14 IDs mit
   dem aktuellen öffentlichen Modellkatalog überein. Eine aktuelle eigene Paid-Preis-/Benchmarktabelle fehlt.
- LM Studio: `model-list.json` mit 67 Einträgen und `gguf-liste.txt` mit 90 Dateien geprüft. Es gibt noch keine nachvollziehbare Reconciliation, keine integrierte lokale Positivliste
   in der Zielmappe und keine sichtbare Base-Model-/Quantisierungszuordnung.
- Arbeitsmappe: Reopen, ZIP-Integrität und Formel-Fehlertokenprüfung bestanden. Die vorhandenen Kostenformeln sind Tokenpreis-Proxies mit undokumentierten Konstanten;
   eine explizite Kosten-je-Aufgabe-/Pareto-Tabelle fehlt. Gesamturteil des Reviews: `Needs revision`;
   die Aufgabe ist als Zielbeschreibung plausibel, aber für einen verlässlich automatisierten, aktuellen und konformen Lauf noch nicht ausreichend spezifiziert.

## Änderungslauf 2026-09-30 21:00 Europe/Berlin

- Produktionsreife Spezifikation ergänzt: vollständige AA-Free-Paginierung mit Snapshot-Metadaten, Vorrang der drei AA-Kompositgruppen, kein Knowledge-Index,
   priorisierte MATH-/AIME-/GPQA-Evidenz und expliziter HF-MATH-Level-5-Fallback.
- Lokale Modellaufnahme auf selbständige Hauptmodelle mit der bestehenden `benchmark_config.py`-Blacklist/Supportfile-Logik und exakter `model_identity.py`-Identität festgelegt;
   keine zusätzliche Ad-hoc-Ausschlussliste.
- OpenRouter auf `OPENROUTER_API_KEY`, offizielle Modell-/Preis-API, getrennte Cachepreise, dynamische Ranking-/Workspace-Evidenz und Sentinel-Behandlung präzisiert.
- Kosten-je-Aufgabe, Pareto-Auswahl, Arbeitsmappen-Provenienz, Reconciliation sowie eine gestufte fail-closed-Fehlerbehandlung mit Gesamt-Lauf-Gates,
   Bereichs-Gates, Zeilenausschlüssen und Warnungen als Produktionsanforderungen festgeschrieben. Die Arbeitsmappe wurde in diesem Änderungslauf nicht verändert.

## Änderungslauf 2026-09-30 22:03 Europe/Berlin

- Die zuvor zu breit formulierte Liste blockierender Anforderungen wurde in vier Ebenen umgesetzt: Gesamt-Lauf-Gates, Bereichs-Gates, Zeilen-/Ranking-Ausschlüsse und Warnungen.
- Die Laufstatus `SUCCESS`, `PARTIAL_SUCCESS`, `NO_UPDATE` und `FAILED` sowie die Regeln zum Erhalt unveränderter Datenbereiche bei Teilfehlern wurden ergänzt.
- OpenRouter-, LM-Studio- und Hugging-Face-Ausfälle blockieren nun nur die jeweils betroffenen Bereiche; Workbook-, Backup-, Sicherheits-, Integritäts- und neu eingeführte
   Formel-/Identitätsfehler bleiben Gesamt-Lauf-Gates.
- Die Arbeitsmappe wurde in diesem Änderungslauf nicht verändert.

## Änderungslauf 2026-10-10

- Auf ausdrückliche Nutzeranweisung wurde das Original unverändert gesichert als `Preisvergleich OpenCode Go+Zen, Marktplätze.backup_20261010.xlsx` und eine
   separate Arbeitskopie `Preisvergleich OpenCode Go+Zen, Marktplätze_Arbeitskopie_20261010.xlsx` erstellt.
- `OpenCode Go` wurde aus der Arbeitskopie entfernt. Die neue `Vergleich Marktplätze`-Ansicht enthält ausschließlich OpenCode Zen und OpenRouter;
   Together AI, DeepInfra und OpenAI direkt wurden aus dieser Anbieterübersicht entfernt.
- Live-AA-Free-API: 697 Modelle, 4 Seiten, Indexversion 4.3, 58 exakte Modellvarianten mit Intelligence Index > 40. Zusätzlich wurden 15 aktuelle OpenRouter-`:free`-Modelle
   dedupliziert aufgenommen; insgesamt 73 Vergleichszeilen, davon 10 exakte OpenRouter-ID-Treffer.
- AA-Snapshot ohne Schlüssel kanonisch unter `data/artificial-analysis-free-snapshot-20261010.json`, SHA-256 wird beim Lauf neu dokumentiert;
   die frühere `Doku-intern`-Kopie bleibt als historische Kompatibilitätskopie erhalten.
- Fail-closed: Effort-/Release-Varianten erben keinen Basispreis ohne exakte Identität; fehlende Preise und nicht vorhandene OpenRouter-IDs bleiben leer
  bzw. `unverified`. LibreOffice-PDF/XLSX-Roundtrip, ZIP- und Formelprüfung bestanden.

## Änderungslauf 2026-09-30 23:30 Europe/Berlin

- Die neue User-Umgebungsvariable `OPENROUTER_MANAGEMENT_KEY` gegen `https://openrouter.ai/api/v1/benchmarks` getestet; sie war in der User-Umgebung vorhanden,
   aber nicht als bereits laufende Prozessvariable vererbt.
- Vollabfragen ohne `max_results` für `source=artificial-analysis` und `task_type=intelligence`, `coding` und `agentic` erfolgreich geprüft:
   HTTP 200, konsistente `meta`-Werte und Übereinstimmung von Zeilenanzahl, `meta.model_count` und eindeutigen `model_permaslug`-Werten.
- Die Automationsregel trennt nun `OPENROUTER_API_KEY` für Preise/Modelle von `OPENROUTER_MANAGEMENT_KEY` für Benchmarks und dokumentiert,
   dass `task_type` aus Anfrage und `meta` stammt und nicht zwingend je Datenzeile vorhanden ist.
- Die Arbeitsmappe wurde in diesem Änderungslauf nicht verändert.

## Änderungslauf 2026-09-30 23:14 Europe/Berlin

- Die offizielle OpenRouter-Benchmark-API `https://openrouter.ai/api/v1/benchmarks` als zweite Benchmark-Transportebene ergänzt.
- Für den Fallback die drei expliziten Artificial-Analysis-Abfragen über `source=artificial-analysis` mit `task_type=intelligence`, `coding` und `agentic` festgelegt;
   `benchmark_source`, `transport_source`, `fallback_level`, `meta`-Felder und exakte Modell-IDs müssen erhalten bleiben.
- OpenRouter-eigene Benchmarks über `source=openrouter`/`benchmark_type` als getrennte Ergänzung definiert; Preis-API, AA-Transport und OpenRouter-eigene Benchmark-Evidenz bleiben getrennt.
- Die Arbeitsmappe wurde in diesem Änderungslauf nicht verändert.

## Nachbesserung 2026-10-10

- Der aktualisierte `OPENROUTER_MANAGEMENT_KEY` war in der laufenden Umgebung verfügbar. Die drei offiziellen OpenRouter-AA-Abfragen antworteten mit HTTP 200 und
   validen Metadaten: intelligence=346, coding=152, agentic=108.
- In der Arbeitskopie wurden separate Spalten für `OR AA model_permaslug`, OR AA Intelligence/Coding/Agentic, `as_of` und Transportstatus ergänzt.
   27 der 73 Vergleichszeilen haben einen exakten Display-Name-/Permaslug-Treffer und sind als transportiert-verifiziert markiert; direkte AA-Werte bleiben Primärwerte.
- Ein zwischenzeitlicher Merge-Konflikt im Quellenblock wurde durch Neuaufbau aus dem unveränderten Original behoben. Backup blieb unverändert;
   LibreOffice-PDF/XLSX-Roundtrip, Merge-, Formel- und ZIP-Prüfung bestanden.

## Pfadkorrektur 2026-10-10

- Der nicht geheime AA-Snapshot wurde byte-identisch nach `data/artificial-analysis-free-snapshot-20261010.json` kopiert.
   Die `Doku-intern`-Datei bleibt als historische Kompatibilitätskopie erhalten.
- `automation.toml`, der Workbook-Update-Helper und die Automation-Dokumentation verweisen nun auf `data/` als kanonischen Datenpfad;
   OpenRouter-Preis- und Benchmark-Endpunkte sowie getrennte `benchmark_source`/`transport_source` bleiben dokumentiert.

## Nachbesserung Arbeitskopie 2026-10-10

- Die geöffnete Arbeitskopie war durch eine laufende Calc-Sitzung schreibgesperrt. Daher wurde die aktualisierte Datei als
   `Preisvergleich OpenCode Go+Zen, Marktplätze_Arbeitskopie_20261010_aktualisiert.xlsx` erzeugt;
   `..._Arbeitskopie_20261010.xlsx` blieb unverändert und erhielt zusätzlich den Sicherungspunkt `..._aktualisiert.before_fill_20261010.xlsx`.
- OpenCode Zen: 43 Preiszeilen aus der offiziellen Zen-Preistabelle, 40 exakte AA Coding-Indizes und 34 exakte AA Agentic-Indizes.
   MATH-500, separater Agentic-Coding-Test und Instruction Following bleiben bei fehlender Primärquelle `unverified`.
- OpenRouter: öffentliche Modellkatalogabfrage mit 458 Modellen; vier weitere eindeutige aktuelle Modell-ID-Preiszuordnungen ergänzt.
   Qualitäts-/Effort-/Release-Varianten ohne identische öffentliche Provider-ID erben keinen Basispreis und bleiben `unverified`.
- Direkte AA-Abfrage lieferte 697 Modelle live; der kanonische Snapshot bleibt als dokumentierter Fallback erhalten.
   Struktur-, Formel-, ZIP- und LibreOffice-PDF-Prüfungen bestanden; Original und Backup sind byte-identisch.

## Kanonischer Projektordner und OpenRouter-Logprofil ab 2026-10-13

- Der kanonische Projektordner für alle nicht geheimen Daten, Reports, Snapshots, Arbeitskopien und Prüfergebnisse ist
   `$HOME\Python-Projekte\automatisierter Benchmark-Abgleich`. Der Skill bleibt ausschließlich unter `$HOME\.agents\skills\monthly-price-benchmark-workbook\`.
- **Keine Veröffentlichung nach außen (Entscheidung 2026-11-03):** Der Lauf erzeugt und ändert ausschließlich Dateien im kanonischen Projektordner;
   ein Zugriff auf das Benutzerverzeichnis `Documents` oder andere Ordner außerhalb des Projektordners findet nicht statt. Backup, getrennte Arbeitskopie, Reopen-,
     ZIP-, Formel- und LibreOffice-Renderprüfung gelten unverändert für die Projekt-Arbeitskopie.
     Im Projektordner bleiben datierte Dateinamen erhalten (`..._aktualisiert_<JJJJMMTT>_v<N>.xlsx`); alte Fassungen bleiben liegen und werden nur auf ausdrückliche Anweisung des Nutzers gelöscht.
- Der OpenRouter-Export `openrouter_activity_2026-10-13.csv` und die Auswertung `analysis\openrouter_token_profile.py` sind die reproduzierbare Grundlage
   für die empirische Tokenrelation. 585 Zeilen, 11 Modelle, 7 Provider, 7 aktive Tage; Primärkohorte 582 Zeilen.
- Definition: uncached input = `tokens_prompt - tokens_cached`; Cache separat; Output = `tokens_completion`; Reasoning separat, nicht nochmals addieren.
   Primärkohorte aggregiert Cache/uncached Input = 2,095181 und Output/uncached Input = 0,022736. Cache-aktive Teilkohorte: 143 von 582 Zeilen, Cache/uncached Input = 17,3074 und
   Output/uncached Input = 0,1553.
- Diese Werte sind ein empirisches Nutzungsprofil, kein automatisch ableitbarer Preisfaktor. Ein Koeffizient wie `10*cached_read` muss im Workbook als
   Volumenverhältnis, Taskprofilgewicht oder Preis-/Nutzungskoeffizient sowie mit Zeitraum, Stichprobe, Aufgabenmix, Ausreißerbehandlung, Einheiten und Aktualisierungsregel dokumentiert werden.
- Unveränderte Sicherung der vorherigen Automation-Memory liegt unter `$HOME\Python-Projekte\automatisierter Benchmark-Abgleich\automation\memory.before_project_migration_20261013.md`.

## Kostenabgleich aus dem OpenRouter-Log 2026-10-13

- Für die Kostenprofilbildung nicht den Median der Einzelzeilen verwenden, sondern zwei nach Aufgabenzeilen gewichtete Profile: ohne Cache (`cache=0`, nur `output/uncached_input`)
   und mit Cache (`cache/uncached_input` sowie `output/uncached_input`).
- Primärkohorte: 439 von 582 Aufgaben ohne Cache (75,43 %) und 143 mit Cache (24,57 %). Die beobachteten Kostenanteile betragen 63,05 % beziehungsweise 36,95 %.
- Die aggregierten Ist-Kosten aus `cost_total` betragen ohne Cache 4,410194 USD beziehungsweise 0,010046 USD je Aufgabe; mit Cache 2,584599 USD beziehungsweise 0,018074 USD je Aufgabe.
   Die nach Aufgabenanteil gewichtete Ist-Kosten betragen 0,012019 USD je Aufgabe; die Rekonstruktion hat Residuum 0.
- `cost_cache` ist als signiertes Kosten-Adjustment zu behandeln, nicht als positiver Cachepreis. Im Cache-Profil beträgt das Adjustment -14,325894 USD.
   Die eigentliche Preisformel bleibt `((uncached_input * input_price) + (cache * cache_price) + (output * output_price)) / 1_000_000`;
   dafür ist ein zeitlich passender, exakter Modell-/Provider-Preissnapshot erforderlich.

## Vollperioden-Abrechnung 2026-10-13

- Für den Abgleich des Kontenverbrauchs ist der längere Export `openrouter_activity_since_ 2nd_June_2026-10-13.csv` maßgeblich.
   Er umfasst 988 gültige Tokenzeilen vom 02.06.2026 bis zum letzten vorhandenen Eintrag am 12.10.2026; der Log ist damit gegenüber der früheren Sieben-Tage-Kurzstichprobe zu bevorzugen.
- Die vom Nutzer bereitgestellte Kontenreferenz beträgt 12,78 USD: zwei Aufladungen zu je 10,00 USD abzüglich 7,22 USD Restbetrag.
   Diese Referenz ist in `docs\openrouter_billing_reference_20261013.md` dokumentiert und darf nicht als API-Kontostand ausgegeben werden.
- Reproduzierbarer Lauf: `python analysis\openrouter_token_profile.py --input "openrouter_activity_since_ 2nd_June_2026-10-13.csv" --json analysis\openrouter_token_profile_since_20260602_20261013.json --markdown analysis\openrouter_token_profile_since_20260602_20261013.md --billing-total 12.78 --billing-period-start 2026-06-02 --billing-period-end 2026-10-13`.
- Der vollständige Logwert `cost_total` beträgt 12,782220 USD; die Differenz zur Kontenreferenz beträgt 0,002220 USD und liegt innerhalb der Prüftoleranz von 0,01 USD.
   Weil der letzte Logeintrag am 12.10.2026 liegt, während die Kontenreferenz bis 13.10.2026 reicht, lautet der Status `match_within_cent_tolerance_but_log_coverage_incomplete`.
   Für diesen Abgleich werden alle gültigen Logzeilen einschließlich `length`-begrenzter Requests verwendet.
   Die zwei empirischen Cache-/Nicht-Cache-Profile werden weiterhin nur aus der Primärkohorte gebildet und nach Anfragezahl gewichtet.

## Workbook-Refresh 2026-10-13

- Die geprüfte Arbeitskopie `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013.xlsx` wurde nach erfolgreicher QA als
   kanonische Projektmappe `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx` übernommen.
   Das Backup `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze.backup_20261013.xlsx` bewahrt den vorherigen Stand byte-identisch; die externe Veröffentlichungsdatei blieb unverändert.
- Direkte AA-Free-API: 699 Datensätze, 4 Seiten, Indexversion 4.3. OpenRouter: 462 Katalogmodelle und 15 aktuelle `:free`-Modelle.
   OpenRouter-AA-Transport: 347 Intelligence-, 152 Coding- und 108 Agentic-Zeilen; die Provenienzfelder `benchmark_source=artificial-analysis` und `transport_source=openrouter` bleiben getrennt.
- OpenCode Zen: 104 offizielle Preiszeilen. Der zentrale Vergleich enthält 60 AA-Varianten mit Intelligence Index > 40 plus 15 aktuelle OpenRouter-Free-Varianten.
   Knowledge wird nicht als aktive Dimension verwendet; MATH-500, AIME 2025/2026, GPQA Diamond und HF MATH Level 5 bleiben exakte, getrennte Evidenzfelder.
- Das empirische Vollperioden-Kostenprofil umfasst 988 gültige Logzeilen. Die gewichtete Primärrelation beträgt 0,013043 USD je Aufgabe; die rekonstruierte Abweichung ist 0.
   Die fehlenden OpenRouter-Zeilen am 13.10. sind fachlich erwartbar, weil der aktuelle Chat direkt über OpenAI lief; 12,782220 USD gegen 12,78 USD gelten damit als centgenauer Abgleich.
- Der LM-Studio-Bereich wurde nicht aktualisiert, weil `D:\LLM-Modelle\models\model-list.json`, `D:\LLM-Modelle\models\gguf-liste.txt` und die lokalen API-Endpunkte nicht verfügbar waren.
   Vorhandene lokale Zeilen wurden erhalten und als `not updated` gekennzeichnet. Gesamtstatus des Refreshs: `PARTIAL_SUCCESS`.
- Prüfnachweis: Python-/Ruff-Lauf, Reopen, 256 Formeln ohne Formel-Fehlertoken, ZIP-Integrität, LibreOffice-XLSX-Roundtrip mit Formelneuberechnung, PDF-/PNG-Renderprüfung.
   Laufbericht: `review\workbook_refresh_20261013.md`.

## Nachbesserung Vergleich Marktplätze 2026-10-13

- Die zentrale Vergleichstabelle wurde auf die tatsächliche Datenabdeckung erweitert: 699 AA-Datensätze, 689 eindeutige Varianten mit mindestens einem AA-Composite-Index,
   461 OpenRouter-Katalogmodelle und 356 preisbehaftete Short-Context-Modelle. Die v2-Arbeitskopie enthält 900 Datenzeilen.
- OpenRouter-Benchmarkwerte und die frühere OR-AA-Transportdarstellung wurden aus dem aktiven Workbook entfernt. AA ist die alleinige Benchmarkquelle;
   OpenRouter liefert nur Modelle, Provider-IDs, Short-Context-Auswahl und Preise.
- Der neue deterministische Modellabgleich normalisiert Basisname/Version, Annex und Reasoning-Effort und verwendet den Provider als Tie-Breaker. 151 eindeutige AA-Varianten
   erhielten mindestens eine OpenRouter-Preiszuordnung; mehrere Provider-IDs bleiben als separate Preiszeilen sichtbar.
- Die Spalten enthalten 695 AA-Intelligence-, 258 AA-Coding- und 166 AA-Agentic-Werte, 459 OpenRouter-Preiszeilen und 459 berechnete OpenRouter-Kosten je Aufgabe.
   Fehlende Providerzuordnung bleibt leer; keine Preis- oder Benchmarkvererbung über unklare Varianten.
- Nur kurze Kontextvarianten werden priorisiert; ausdrücklich long/extended gekennzeichnete Varianten werden ausgelassen.
    Der Effort-Status weist aus, wenn eine Seite keinen Effort veröffentlicht.
- Die v2-Datei `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013_v2.xlsx` wurde nach Reopen, Formel-, ZIP- und LibreOffice-Renderprüfung als
   kanonische Projektmappe übernommen. Die ältere `_aktualisiert_20261013.xlsx` war zunächst gesperrt, wurde nach dem Schließen erfolgreich durch v2 ersetzt und ist nun byte-identisch.
   Bericht: `review\workbook_refresh_20261013_v2.md`.

## LibreOffice-Windows-Laufzeit 2026-10-14

- Für alle XLSX-/Calc-/UNO-Prüfungen ist `$HOME\.agents\references\libreoffice-windows-runtime.md` maßgeblich. `soffice.com` und das installierte `python-core-*` werden
   dynamisch unter `C:\Program Files\LibreOffice\program` aufgelöst.
- Die lokale Meldung `Could not find platform independent libraries <prefix>` entsteht, wenn LibreOffice seinen eingebetteten Python-Provider ohne passende Standardbibliothek startet.
  Für eine normale `soffice`-Konvertierung werden geerbte `PYTHONHOME`-/`PYTHONPATH`-Werte nur im Kindprozess temporär entfernt und danach restauriert.
  Zusätzliche `PYTHONHOME`-/`PYTHONPATH`-Werte dürfen nur für einen ausdrücklich benötigten Aufruf von LibreOffice `program\python.exe` gesetzt werden.
  Diese Variablen niemals global setzen, weil sie den normalen Python-3.12-Interpreter stören können.
- Vor dem Start `soffice.com`, `python-core-*\lib\os.py`, eine passende `program\python*.dll` und `program\python.exe -c "import uno"` prüfen.
   Für jede Neuberechnung/Konvertierung eine XLSX-Arbeitskopie und ein isoliertes `-env:UserInstallation=file:///...`-Profil verwenden; die Eingabedatei nicht überschreiben.
- Ein isolierter Einzeltest mit temporär bereinigter Kindprozessumgebung unterdrückte die Warnung und endete zunächst mit Exitcode 0.
   Wiederholte Headless-Konvertierungen auf diesem System endeten jedoch später mit `0xC0000409`; die Python-Umgebungsbereinigung ist daher kein stabiler Installationsfix.
   Der stabile Smoke-Test `program\python.exe -c "import uno"` lief erfolgreich. Bis zur Reparatur/Aktualisierung von LibreOffice oder einem reproduzierbar stabilen Launcher bleibt der Headless-Roundtrip `qa_pending`; ein erzeugtes Output-Dokument zählt nur nach Exitcode-, Output-, Reopen- und ZIP-Prüfung als bestanden.
- Die Python-Pfadkorrektur behebt nicht automatisch Diagrammverluste beim OOXML-/Calc-Roundtrip.
   Native Calc-Diagramme bei Bedarf über UNO erzeugen/anpassen und nach dem Speichern erneut mit UNO sowie PDF/PNG prüfen.

## Diagramm-Cache-Reparatur 2026-10-14

- Die V18-Arbeitskopie enthielt gültige XY-Formelbezüge, aber keine `numCache`-Werte in `xl/charts/chart1.xml`.
   LibreOffice importierte deshalb einen leeren Diagrammrahmen, obwohl die Hilfsbereiche und die Pareto-Daten vorhanden waren.
- `automation\refresh_workbook_20261013.py` schreibt nach dem normalen `openpyxl`-Speichern nun einen initialen Cache für die Hauptserie, die Pareto-Serie und die festen Pareto-Beschriftungsserien.
   Die Formelreferenzen bleiben erhalten; der Cache ist der sichtbare Startzustand und ersetzt keine spätere Neuberechnung.
- Die Reparatur wurde auf V19 angewendet: 239 Hauptpunkte, 10 Pareto-Punkte, Pareto-Beschriftungsserien, ZIP-Test erfolgreich.
   Die LibreOffice-Renderprüfung blieb wegen des lokalen `0xC0000409`-Absturzes `qa_pending`.
- V19 ist nur als sichtbarer Cache-Snapshot geeignet: LibreOffice zeigte die Punkte, übernahm Änderungen an `E4` aber nicht zuverlässig, weil statische `numCache`-Werte und
   zwei unsichtbare Grenzserien das alte X-Maximum festhielten.
- Die dynamische Produktionsvariante V20 entfernt diese statischen Caches und Grenzserien. Haupt-, Pareto- und Labelserien referenzieren ausschließlich die
   formelbasierten Hilfsbereiche `N/O` und `Y/Z`; `calcMode=auto`, `fullCalcOnLoad=true` und `forceFullCalc=true` bleiben gesetzt.
   Für künftige Monatsläufe darf `add_scatter_chart_caches()` nicht aufgerufen werden.
- V20 blieb beim Öffnen in Calc leer, weil die Formelzellen keine gespeicherten `<v>`-Ergebnisse enthielten.
   Die V21-Variante schreibt initiale Ergebnis-Caches direkt in die Formelzellen `N/O`, `Y/Z` und `P260:Q261`, nicht in die Diagramm-XML.
   Diese Variante ist für den GUI-Test mit `E4`/`F9` zu verwenden.

## Diagramm-/Cache-Preis-Nachbesserung V22 2026-10-14

- Der Monatsrefresh in `automation\refresh_workbook_20261013.py` erzeugt V22 auf Basis der V21-Arbeitsmappe.
   `E4` filtert weiter Diagrammpunkte; zusätzlich setzt eine dynamische XY-Grenzserie die Zellgrenzen `C4/E4` und `G4/I4` als Datenendpunkte,
   sodass Calc die automatische Achse nach Neuberechnung anpasst. Automatische Ticks können über den Maximalwert hinaus gerundet sein.
- Diagramm-Hilfsspalten `N:AA` sind ausgeblendet. Damit Calc und Excel sie weiterhin plotten, muss OOXML `plotVisOnly=0` gesetzt bleiben (`chart.visible_cells_only=False`).
   Ohne diese Einstellung ist ein leerer Diagrammrahmen trotz valider Zellbereiche möglich.
- Bei einem cache-aktiven empirischen Taskprofil gilt fehlender OpenRouter-/Zen-Cache-Read-Preis als `unverified`, nicht als 0.
   Die Taskkostenformel bleibt leer, die Vergleichszeile bekommt einen Statushinweis und die Zeile fließt weder in den Intelligence-Kostenplot noch in Pareto ein.
   Ein ausdrücklich numerischer Preis 0 bleibt zulässig.
- Für den geprüften V22-Stand: 132 OpenRouter-Preiszeilen ohne Cache-Read-Preis, darunter 46 von 254 AA/OpenRouter-Zuordnungen; 208 Diagramm-Kandidatenzeilen und 9 Pareto-Kandidaten.
   Bei gespeichertem `E4=100` bleiben 196 Hauptpunkte im sichtbaren Bereich. Im Calc-Test änderte `E4` den Grenzserien-Endpunkt unmittelbar von 100 auf 50; die automatische Tick-Skala
   rundete die oberen sichtbaren Ticks entsprechend auf 120 bzw. 60.
- Bericht: `review\workbook_chart_and_cache_fix_20261014_v22.md`. Die Testkopie wurde in Calc interaktiv auf die Achsenänderung geprüft.
   V22 selbst wurde von LibreOffice neu berechnet und gespeichert und danach strukturell validiert; ein gesonderter letzter Neuöffnungsversuch scheiterte an einem LibreOffice-Crash und bleibt `qa_pending`.
- Effort-Varianten künftig nicht unscharf oder per Wildcard verheiraten. Standard ist exakter Effort-Abgleich; eine Preisvererbung auf andere Efforts darf nur
   über eine ausdrücklich geprüfte, belegte Alias-Freigabe erfolgen. Ungeklärte Paare bleiben aus Taskkosten/Pareto ausgeschlossen.

## Workbook-Formatierung und Pareto-Kennzeichnung 2026-10-14

- Zahlen in Tabellen standardmäßig mit einer Nachkommastelle darstellen. Laufende Nummern und Kontextlängen bleiben ganze Zahlen.
   Preis- und Taskkosten werden als USD mit vorangestelltem `$` angezeigt: zwei Nachkommastellen, bei nicht-null Beträgen unter $0,05 drei Nachkommastellen;
   falls drei Stellen einen nicht-null Wert weiterhin als `$0.000` erscheinen ließen, ist mehr Präzision zu zeigen, statt einen falschen Nullwert darzustellen.
   Semantische Datumsfelder bleiben Datumswerte/-anzeigen.
- Sichtbare Tabellenbereiche mit dünnen Innen- und Außenlinien formatieren; Calc-Gitternetzlinien eingeschaltet lassen.
   Ausschließlich tatsächliche Tabellenbereiche formatieren, nicht die im XLSX durch Formatierungsreste künstlich aufgeblähten `max_row`-/`max_column`-Flächen.
- Im Blatt `OpenRouter Modelle` die Mitgliedschaft an derselben vollständigen Pareto-Frontier kennzeichnen wie im letzten Blatt `AA Intelligence vs OR Kosten`:
   beschriftetes Frontier-Modell exakt in `Vergleich Marktplätze` finden, dessen `OpenRouter model ID` exakt übernehmen und damit den OpenRouter-Katalog abgleichen.
   Keine Fuzzy-Namenszuordnung. Achsenfenster wie E4 blenden Punkte nur sichtbar aus und ändern nicht die Frontier-Mitgliedschaft.
- Das Kennzeichen und die exakten AA-Varianten in getrennten Spalten zeigen; Pareto-Zeilen leicht grün hervorheben.
   Bei fehlendem oder mehrdeutigem Namens-/ID-Pfad die Markierung nicht raten, sondern als Fehler melden.

## AA-Coding-Kosten-Diagramm 2026-10-15

- Im letzten Tabellenblatt `AA Intelligence vs OR Kosten` stehen zwei native XY-Diagramme: AA Intelligence Index und AA Coding Index,
   jeweils über verifizierten OpenRouter-Taskkosten × 1000 (USD). Die Coding-Auswahl nimmt ausschließlich numerische, verifizierte AA Coding Scores und Taskkosten;
   fehlende oder nicht vergleichbare Werte werden ausgelassen, nicht als 0 ersetzt.
- Die Coding-Grafik hat eine eigene Pareto-Frontier (Kosten minimieren, Coding Index maximieren) mit dauerhaft sichtbaren Modellnamen nur an den Frontier-Punkten.
   Die Frontier-Mitgliedschaft bleibt vom sichtbaren E4-Fenster unabhängig.
- Beide Diagramme teilen die E4-X-Max-Steuerung über die dynamische XY-Grenzserie `Q214:Q215` (C4/E4). Wichtig für openpyxl: `Series(y_values, x_values)` erwartet zuerst Y, dann X.
   Daher muss die Coding-Grenzserie die Y-Werte `AN214:AN215` (0/100) und danach die X-Werte `Q214:Q215` erhalten.
   Vertauschte Referenzen filtern zwar Punkte mit E4, lassen die Coding-X-Achse aber auf einer zu großen automatischen Skala.
- Die Coding-Y-Achse bleibt auf 0–100. Hilfsbereiche `O:AB` und `AC:AN` bleiben ausgeblendet; `chart.visible_cells_only=False` muss erhalten bleiben.
- Im Stand V25: 109 numerische Coding-/Taskkosten-Paare und 7 Coding-Pareto-Punkte. Bei E4=5 sind 32 Punkte und 3 Pareto-Punkte innerhalb des Fensters;
   ein Calc-Test auf einer Prüfkopie mit E4=50 ergab 90 Punkte und 6 Pareto-Punkte. Die automatische X-Tick-Skala rundete bis 60, während die Grenzserie exakt bei 50 endete.
- Bericht: `review\workbook_aa_coding_cost_chart_20261015_v25.md`. V23 und seine byte-identische Sicherung sowie V24 blieben unverändert; V25 ist die korrigierte Ausgabe.

## Calc-F9-Diagrammplatzierung 2026-10-15

- Diagrammobjekte nicht in den ausgeblendeten Hilfsspalten `O:AN` verankern. Calc kann diese Spalten beim XLSX-Roundtrip zusammenziehen;
   dadurch lagen beide Diagramme im sichtbaren Bereich auf demselben Anker und das Coding-Diagramm wanderte weit nach unten.
- Im Generator das Intelligence-Diagramm bei `AO5` und Coding-Diagramm bei `AZ5` verankern. Im Calc/UNO-Nachbearbeitungsschritt die zwei `OLE2Shape`-Diagramme auf dem `DrawPage`
   identifizieren und das Coding-Diagramm rechts neben das Intelligence-Diagramm setzen (Abstand 25 mm), anschließend `calculateAll()`, speichern und erneut öffnen.
- Regressionstest auf einer getrennten Arbeitskopie: E4 von 30 auf 50 ändern, `calculateAll()` ausführen und speichern;
   beide Diagramme müssen nach dem erneuten Öffnen vorhanden und nebeneinander sein. Erwartet: 12 Intelligence- und 10 Coding-Datenreihen;
   Grenzserie endet exakt bei E4, während Calc sichtbare Ticks auf einen runden Schritt (z. B. 60) aufrunden darf.
- V28-Prüfung: bei E4=30 sind 142 Intelligence- und 68 Coding-Paare im Fenster; bei E4=50 sind es 179 und 90. Beide Kurven, Pareto-Beschriftungen und USD-X-Achsen
   wurden in einem Calc-PDF-Render visuell bestätigt.
- Bericht und geprüfte Ausgabe: `review\workbook_chart_position_after_f9_20261015_v28.md` und `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v28.xlsx`.

## Automationskonfiguration 2026-11-03

- Befund: Der planmäßige Lauf am 01.11.2026 hat nicht zu Ende geführt. Der Lauf startete um 15:43 Uhr statt 09:00 Uhr - das 09:00-Fenster fiel aus,
   weil die Codex-App zu diesem Zeitpunkt nicht aktiv war - und brach nach 30 Sekunden ohne Abschlussmeldung ab.
   Der Turn blieb im Status `inProgress`; es entstand keine Workbook-Änderung und kein Memory-Eintrag.
   Am 01.10.2026 zeigte sich dasselbe Muster (Abbruch nach rund zwei Minuten).
- Ursache 1 (Schreibrechte): Die aktive App-Konfiguration enthielt in `cwds` nur den Ordner `$HOME\Python-Projekte\Benchmarks`.
   Der kanonische Projektordner und der Veröffentlichungsordner waren für den Lauf nur lesbar; der Agent hat das im Lauf selbst benannt.
- Ursache 2 (Projektbezug): `target.project_id` zeigte auf die nicht mehr existierende Projekt-ID `b1bf0891-d06d-4d0b-9289-0c577acca48d`.
- Ursache 3 (Modell): Das Modellfeld der Automation wurde nicht durchgesetzt; der Lauf verwendete den globalen Standard statt des konfigurierten Modells.
- Korrektur: `cwds` enthält jetzt den kanonischen Projektordner und `$HOME\Python-Projekte\Benchmarks`; `target.project_id` ist `01a135c2-1b1e-7272-adbd-ce2c3ff9b76a`;
   `model` ist `opencode-go/gpt-6-luna` (provider-qualifiziert und im aktuellen Proxy-Katalog vorhanden; `gpt-5.6-luna` existiert dort nicht mehr);
   `reasoning_effort` bleibt `medium`; `published_workbook` zeigt auf die real existierende Datei `Preisvergleich OpenCode Go+Zen, Marktplätze_20261013.xlsx`;
   `working_workbook` zeigt auf `Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v28.xlsx`.
   Der Termin wurde am selben Tag auf 14:00 Uhr verschoben (Nutzerwunsch: kein Frühstart, das 09:00-Fenster fiel am 01.11.2026,
   weil der Rechner und die App um diese Zeit nicht aktiv waren); `status = "ACTIVE"` bleibt unverändert.
- Backups: `automation\automation.toml.before_cwd_project_sync_20261103.toml` im Projekt sowie `automation.toml.bak_20261103_before_cwd_project_sync` und
    `memory.md.bak_20261103_before_memory_sync` im App-Automationsordner. Die App-Kopie dieser Memory-Datei wurde mit der Projektkopie synchronisiert; vorher enthielt sie nur 13 der 22 Abschnitte.
- `OPENROUTER_MANAGEMENT_KEY` ist nicht gesetzt und wird nicht benötigt:
    Der aktive Refresh übernimmt OpenRouter-Benchmarkwerte bewusst nicht (Artificial Analysis ist die einzige Benchmarkquelle), und
    der optionale Transportfallback akzeptiert nachweislich auch den normalen `OPENROUTER_API_KEY` (am 03.11.2026 gegen `https://openrouter.ai/api/v1/benchmarks`
    verifiziert: HTTP 200 fuer intelligence, coding und agentic).
    Die Aufforderung im Automations-Prompt, den Management-Key zu verwenden und `OPENROUTER_API_KEY` für Benchmarkabfragen zu verbieten, war Widerspruch zur Policy und ist entfernt.
    Ein fehlender oder nicht authentifizierter Benchmark-Transport darf den Lauf nicht abbrechen und wird als Teilabdeckung ausgewiesen.
    `automation\set_openrouter_management_key.ps1` bleibt als optionales Hilfsskit vorhanden und wird nur benötigt, wenn bewusst ein eigener Management-Key verwendet werden soll;
    der Schlüssel wird nie in Dateien, Snapshots oder Berichten dokumentiert.
- Terminverschiebung 2026-11-03: Der Monatslauf läuft jetzt am 1. des Monats um **14:00 Uhr** Europe/Berlin (vorher 09:00), der Wächter am 2. des Monats um **14:00 Uhr** (vorher 09:15).
   Begründung: Der Nutzer ist Langschläfer; ein Morgenfenster wird regelmäßig verpasst, weil Rechner und App um 09:00 Uhr nicht laufen.
   Die Windows-Anmeldeaufgabe zum Start der Codex-App bleibt als zusätzliche Absicherung bestehen.
- Archivierung 2026-11-03: Das Einmal-Artefakt des Workbook-Refreshs vom 13.10.2026 (`refresh_workbook_20261013.py` und seine drei Vorstände) wurde
   nach `automation/archive/` verschoben und dort mit README als Historie dokumentiert. Der aktive Prompt, dieser Skill und die Policy verweisen
   ausschließlich auf `analysis/openrouter_token_profile.py`; das Skript ist ohnehin nicht wiederholbar (feste Snapshot-Namen, `WORKBOOK`-Konstante zeigt auf eine nicht mehr existierende Datei).
   Die verbindlichen Regeln stehen in diesem Memory, im Skill und in `references/policy.md`; `automation/apply_calc_xy_labels.py` bleibt als Umsetzung der Calc-F9-Diagrammplatzierung im aktiven Ordner.
- Schreibzugriffe 2026-11-03: Der Codex-Projektordner `$HOME\Python-Projekte\automatisierter Benchmark-Abgleich` hat nur noch den kanonischen Ordner als Root;
   die `cwds` der Automation und des Wächters wurden entsprechend auf diesen Ordner beschränkt. `$HOME\Python-Projekte\Benchmarks` wird vom Monatslauf **gelesen**
   (Identitäts- und Inventarlogik in `src\benchmark_config.py` und `src\model_identity.py`, Pflichtenheft in `Doku-intern\`), aber **nicht geschrieben**.
   Die Abhängigkeit ist damit dokumentiert und einseitig.
- Versionierung 2026-11-03: Der kanonische Projektordner ist ein eigenständiges Git-Repository; `.gitignore` und `README.md` legen die Einbeziehungsregeln fest.
   Die Abhängigkeit zum Benchmarks-Projekt ist eine reine Leseabhängigkeit und kein Git-Submodul.
- Entscheidung 2026-11-03 (Nutzer, fortgeschrieben): Es bleibt bei datierten Dateinamen - bessere Nachvollziehbarkeit und Nachprüfbarkeit;
   das gilt jetzt für die Arbeitskopien im Projektordner (`workbook\..._aktualisiert_<JJJJMMTT>_v<N>.xlsx`), denn eine Veröffentlichung nach außen entfällt.
   Die Konfiguration führt entsprechend `output_scope` und `output_rule` statt eines Publikationsziels.

## Workbook-Refresh 2026-12-10

- Ziel `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261210_v2.xlsx` (667.766 Byte) mit bytegleichem Backup `.backup_20261210.xlsx`; gelaufen mit der damals gültigen Fassung von `automation\refresh_workbook.py`, also noch vor der Umstellung auf Artificial Analysis als alleinige Benchmarkquelle.
- Status `PARTIAL_SUCCESS`: Die externen Quellen und die Vergleichstabelle wurden aktualisiert, der lokale LM-Studio-Bereich blieb mangels Inventur/API unverändert.
- Datenquellen des Laufs: Artificial Analysis 789 Datensätze aus 4 Seiten, Indexversion 5, Abruf 2026-12-10T20:30Z; OpenRouter-Katalog mit dem Filter `category=programming&max_price=1&zdr=true` (13 Modelle, 12 davon mit numerischen Preisen); OpenCode-Zen-Preistabelle mit 110 Zeilen; Kostenprofil aus dem älteren Export `openrouter_activity_since_ 2nd_June_2026-10-13.csv` (988 Zeilen, `cost_total` 12,781912 USD) samt Billing-Referenz 12,78 USD.
- Die Arbeitsmappe führte noch das Blatt `OpenRouter Modelle` und die Quelle `opencode-zen`; LM Studio blieb `not updated`.
- Kein Wrapper-Protokoll: Der Lauf wurde nicht über `automation\start_monthly_run.ps1` gestartet.

## Workbook-Refresh 2026-12-11 (Nachhollauf ohne Wrapper-Protokoll)

- Ziel `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261211_v2.xlsx`; Quelle war die Vorfassung `_aktualisiert_20261210_v2.xlsx`, das bytegleiche Backup liegt als `.backup_20261211.xlsx` daneben.
- Status `PARTIAL_SUCCESS`: Artificial Analysis, OpenRouter und das Kostenprofil wurden aktualisiert, der lokale LM-Studio-Bereich blieb unverändert.
- Erster Lauf der umgestellten Pipeline (`automation\refresh_workbook.py`, am 12.12.2026 als `bf5a72d` versioniert): Artificial Analysis ist alleinige Benchmarkquelle, OpenRouter liefert nur Modell-IDs, Short-Context-Auswahl und Preise; das Blatt `OpenRouter Modelle` entfällt.
- Datenquellen des Laufs: Artificial Analysis 792 Datensätze aus 4 Seiten, Indexversion 5, Abruf 2026-12-11T09:39:22Z; OpenRouter 180 Katalogmodelle, davon 180 Short-Context-Modelle mit numerischen Preisen, Abruf 2026-12-11T09:39:23Z; Kostenprofil aus `explorer_total_costs_2026-06-30_2026-12-10.csv` (70 Zeilen, `cost_total` 116,154197 USD) gegen die Nutzerangabe 116,00 USD. LM Studio `not updated`, weil Inventurpfade und lokale API im Lauf nicht verfügbar waren.
- Der Lauf ging direkt über `automation\refresh_workbook.py` und nicht über `automation\start_monthly_run.ps1`; deshalb existiert keine Statusdatei unter `review\monthly-runs\`. `tools\check_monthly_run_status.py` meldete den Monat 12/2026 bis zu diesem Eintrag als `missing` und belegt den Nachweis jetzt über diesen Memory-Eintrag (`evidence: memory`).
- Nachtrag 13.12.2026: Der Nutzer hat die Arbeitsmappe in LibreOffice geöffnet und gespeichert; die Datei wuchs dadurch von 678.138 auf 692.524 Byte. Das ist keine Änderung der Refresh-Pipeline.

## Workbook-Refresh 2026-12-14 (Zwei Pareto-Gruppen)

- Ziel `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261214_v3.xlsx` (681.555 Byte); Quelle war die Nutzerfassung `_aktualisiert_20261211_v2.xlsx` (692.524 Byte), das bytegleiche Backup liegt als `.backup_20261214_v2.xlsx` daneben. Die Suffixe `_v3` und `backup_…_v2` stammen vom Same-Day-Schutz: Am selben Tag lag bereits eine `_20261214_v2.xlsx` aus dem ersten Lauf vor (Free-Marker Größe 6); sie wurde nicht überschrieben. Status `PARTIAL_SUCCESS` (LM Studio `not updated`).
- **Entscheidung 14.12.2026 (Nutzer): Zwei Pareto-Gruppen.** Die Pareto-Grenze wird nur aus kostenpflichtigen Modellen gebildet (Prompt- oder Output-Preis > 0 USD). Free-Modelle (Prompt- und Output-Preis beide 0 USD) bilden eine eigene Gruppe: Nur das Free-Modell mit dem höchsten Intelligence-Wert erhält `JA (Free)` (hellblau) und im Diagramm einen eigenen oranger Einzelpunkt neben der Grenze, keinen Linienpunkt. Begründung: Free-Modelle sind bei OpenRouter volatil und wechseln oft schneller als im Monatsturnus; bisher stellte das beste Free-Modell bei Kosten 0 zwar einen Grenzpunkt, verdrängte aber seit dem starken Muse-Ember-1.1-Free-Modell bezahlte Modelle aus der Grenze (nur 3 Punkte, formal korrekt). Die bezahlte Grenze bleibt jetzt stabil; der Free-Punkt liegt ober- oder unterhalb von ihr.
- Ergebnis dieses Laufs: 6 bezahlte Pareto-Punkte (Solar Mini 4.5 Intelligence 24; DeepSeek V4.1 Flash 1017 (Max) 32; Muse Ember (Max) kostenpflichtig 36; Claude Haiku 5.5 (Max) 37; GPT-6.1 Terra (Max) 51; GPT-6.2 Sol (Max) 57) und 1 Free-Sieger (Muse Ember 1.1 (Max), Intelligence 41 bei Task-Kosten 0). Weitere Free-Modelle mit Intelligence-Wert (GLM-5.3 (Max) 32, GLM-5.3 (Low) 23) bleiben unmarkiert.
- Datenquellen des Laufs: Artificial Analysis 800 Datensätze aus 4 Seiten, Indexversion 5, Abruf 2026-12-14T19:22:09Z; OpenRouter 182 Katalogmodelle, davon 182 Short-Context-Modelle mit numerischen Preisen, Abruf 2026-12-14T19:22:11Z; Kostenprofil aus `explorer_total_costs_2026-06-30_2026-12-10.csv` (70 Zeilen, `cost_total` 116,154197 USD) gegen die Nutzerangabe 116,00 USD. Vergleichstabelle 329 Zeilen, davon 99 mit AA- und OpenRouter-Treffer; Diagramm 97 Zeilen.
- Umsetzung in `automation\refresh_workbook.py`: `is_free_price` (beide Preise exakt 0) und `best_free_candidate` (höchste Intelligence, erster bei Gleichstand) neben `pareto_frontier`; Kandidatentrennung in Vergleichstabelle und Diagramm-Builder, separate Ein-Punkt-Serie des Free-Siegers, Cache-Builder deckt die Hilfsspalten unverändert ab. Tests in `tests\test_refresh_workbook.py` (71 Tests grün). Fußnoten in beiden Blättern nennen die Zwei-Gruppen-Regel.
- Visuelle Prüfung: LibreOffice-Render unter `review\render_20261214\` (gitignored). Der Lauf ging direkt über `automation\refresh_workbook.py`, nicht über `automation\start_monthly_run.ps1`; der Monatsnachweis für 12/2026 bleibt dieser Memory-Eintrag (`evidence: memory`).
- Nachtrag 14.12.2026 (Achsensteuerung): Die Steuerung `E4` funktioniert im Live-Edit (per UNO geprüft: `E4` = 100 → `P104` sofort 100, Achse bis `$120,00`); kleinere Werte ändern die Skala nicht, weil `P104 =MAX($E$4,MAX($V$6:$V$11))` die Achse auf das größte bezahlte Pareto-X (30,69) begrenzt. Auf Entscheidung des Nutzers bleibt diese Untergrenze; die Hinweistexte im Blatt nennen sie jetzt ausdrücklich (Steuerzellen Zeile 4 gelb, Fußnote mit aktuellem Wert 30,69). Dafür wurde die Arbeitsmappe offline als `_aktualisiert_20261214_v4.xlsx` neu erzeugt (gleiche Snapshots wie `_v3`, die nur durch die Hinweistexte überholt ist).

## Workbook-Refresh 2026-12-17 17:46 Europe/Berlin

- Lauf-ID: manuell
- Status: PARTIAL_SUCCESS
- Live-Smoke-Test direkt über `automation\refresh_workbook.py --run-date 2026-12-17` (nicht über `automation\start_monthly_run.ps1`; daher keine Datei unter `review\monthly-runs\`). Quelle `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261214_v4.xlsx` (681.811 Byte, SHA-256 `C68F9C67ED9581291910C51CB3BE74B9A5BF28336736350AEE439C07F500ADFB`), Ziel `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261217_v2.xlsx` (682.403 Byte, SHA-256 `7B3891FC27CF5D658DC7C9CC708B424B2BFF84A316EB0540B03281AD441DE4A8`), Backup `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze.backup_20261217.xlsx` bytegleich zur Quelle.
- Datenquellen des Laufs: Artificial Analysis 801 Datensätze aus 5 Seiten, Indexversion 5, Abruf 2026-12-17T16:46:34.765522+00:00; OpenRouter 181 Katalogmodelle, 181 Short-Context-Modelle mit numerischen Preisen, Abruf 2026-12-17T16:46:35.655575+00:00; Snapshots `data\artificial-analysis-free-snapshot-20261217.json` und `data\openrouter-models-snapshot-20261217.json`. Kostenprofil unverändert `explorer_total_costs_2026-06-30_2026-12-10.csv` (70 Zeilen, `cost_total` 116,154197 USD) gegen Nutzerangabe 116,00 USD. LM Studio `not updated` (Inventurpfade und lokale API nicht verfügbar).
- Ergebnis: Vergleichstabelle 332 Modellzeilen (A–W), davon 201 mit AA-Intelligence und 201 mit Task-Kostenformel; 101 Zeilen mit beiden Werten, 89 AA-Varianten mit Treffer (50 distinct OR-IDs); Diagramm 99 Zeilen. Pareto bezahlt (`JA`): GPT-6.2 Sol (Max) 57, GPT-6.1 Terra (Max) 51, Muse Ember 1.1 (Max) 41 (im aktuellen Katalog kostenpflichtig 0,07/0,35 USD), Tencent Hy4 Flash 24; Free-Sieger `JA (Free)`: GLM-5.3 (Max) 32. `E4` bleibt 10.
- QA: ZIP intakt (23 Einträge), 1.838 Formeln, 0 Fehlerzellen, 1 natives Chart. `review_workbook.py` (Version 1.2) meldet `conformant` mit 0 Findings; zwei beim Live-Lauf erkannte Fehlalarme wurden behoben (Quellen-abhängige `retrieval-missing`-Prüfung; `cost-magic-number`-Regex nicht mehr für `*1000`/`G10*1000`, weiter für `*10`/`10*`), Tests `tests\test_review_workbook.py` auf 23 erweitert. Review-Bericht `review\workbook_review_20261217.json`; Laufbericht `review\workbook_refresh_20261217.md`.
- Visueller Render: `review\render_20261217_v2\` (gitignored), 142 A4-Seiten, 2.562.705 Byte, alle Seiten als PNG gerendert, keine leere Seite; Schlüsselseiten 6, 8, 9, 126, 130, 131, 140 in Vollauflösung gesichtet. Gleiche Layoutbefunde wie `_v4`: Spaltenpaginierung, abgeschnittene Titel, Diagramm auf Seiten 126/130 zerteilt; orange Free-Punkt `GLM-5.3 (Max)` und Pareto-Beschriftungen sichtbar.
- Kein Commit und kein Push der Laufartefakte gemäß Wochenprompt; die Änderungen (inkl. Review-Fix) bleiben zur Prüfung unversioniert.

## Workbook-Refresh 2026-12-17 18:24 Europe/Berlin

- Lauf-ID: manuell
- Status: PARTIAL_SUCCESS
- Korrektur-Neulauf `--offline --run-date 2026-12-17` gegen die Live-Snapshots des Laufs 17:46, nachdem der erste Live-Lauf einen Matching-Fehler zeigte: `DeepSeek V4.1 Flash 1214 (Max)` (AA Intelligence 41, Slug `deepseek-v4-1-flash`) war wegen des versionlosen AA-Slugs auch den OR-Varianten `-1017` (Intelligenz 32), `-1017:tee` und `deepseek-v4.1-flash` (0910) zugeordnet; analog `DeepSeek V4 Pro 0813` mit der alten Vorgängervariante.
- Fix in `automation\refresh_workbook.py`: `aa_identity` bevorzugt ein rein numerisches Release-Suffix aus dem AA-Namen, wenn es den Slug-Schlüssel erweitert (z. B. `deepseekv41flash1214`). Regressionstests in `tests\test_refresh_workbook.py`; Gesamtsuite 152 Tests grün.
- Neues Ziel `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261217_v3.xlsx` (680.801 Byte, SHA-256 `8EACB4A358BFB8CD139EE1E3E3862EFD13408AB74F7A7BF275533E1B5F2B9421`), Backup `.backup_20261217_v2.xlsx` bytegleich zu `_20261214_v4.xlsx`. Die erste Fassung `_20261217_v2.xlsx` bleibt als überholter Zwischenstand liegen.
- Ergebnis `_v3`: 328 Tabellenzeilen, 95 Zeilen mit beiden Werten (48 distinct OR-IDs), 89 AA-Varianten mit Treffer, Diagramm 93 Zeilen; 201 mit AA-Intelligence und Task-Kostenformel; Pareto bezahlt: GPT-6.2 Sol (Max) 57 (0,030691 USD), GPT-6.1 Terra (Max) 51 (0,015345 USD), Muse Ember 1.1 (Max) 41 (0,000865 USD), Tencent Hy4 Flash 24 (0,000486 USD); Free-Sieger GLM-5.3 (Max) 32. `DeepSeek V4.1 Flash 1214 (Max)` erscheint einmal mit `deepseek/deepseek-v4.1-flash-1214` (Task-Kosten 0,001680 USD) und ist von Muse Ember dominiert; `DeepSeek V4.1 Flash 1017 (Max)` getrennt mit Intelligenz 32, `DeepSeek V4 Pro 0813` mit 23/21/13.
- QA: ZIP intakt (23 Einträge), 1.744 Formeln, 0 Fehlerzellen, 1 natives Chart; `review_workbook.py` → `review\workbook_review_20261217_v3.json` `conformant`, 0 Findings; Render `review\render_20261217_v3\` (142 A4-Seiten, 2.507.912 Byte, 142 PNGs, Diagramm-Seiten 126/130 gesichtet). Bericht `review\workbook_refresh_20261217.md` aktualisiert; Manifest-Hashes nachgezogen; kein Commit/Push.
