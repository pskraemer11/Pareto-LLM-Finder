> **Historisch – Stand 2026-10-13.** Dies ist die ursprüngliche Zusammenfassung beider Codex-Chatverläufe und dient als Herkunftsnachweis. Verbindlich sind heute die lokale Projektakte `PLANUNG.md` (nicht versioniert), [README_de.md](../README_de.md), [METHODOLOGY_de.md](../METHODOLOGY_de.md), `docs/adr/` und die [Policy](../skills/monthly-price-benchmark-workbook/references/policy.md).
>
> Korrekturen gegenüber dem damaligen Stand (17.12.2026): Der Turnus ist wöchentlich (montags 14:00 Uhr). Artificial Analysis veröffentlicht keinen Coding- und keinen Agentic-Index mehr; es gilt nur der Intelligence Index. OpenCode-Zen-/Go-Preisspalten und das OpenAI-Blatt sind entfallen. Der OpenRouter-Transportfallback für AA-Benchmarks und der Management-Key sind nicht mehr Teil des Ablaufs. `max_price=2` begrenzt den Katalog; die aktive Identitäts- und Matching-Logik liegt in `automation/refresh_workbook.py`, nicht im Submodul `external/benchmarks`. Die lokale LM-Studio-Inventur ist vom Refresh getrennt.

## Zusammenfassung Monatlicher Preis- und Benchmark-Abgleich_2 aus Codex / Projekt Benchmarks

Die beiden Chatverläufe behandeln dasselbe Vorhaben, aber mit unterschiedlichen Schwerpunkten:

- `Monatlicher Preis- und Benchmark-Abgleich_1` dokumentiert vor allem die praktische Excel-Aktualisierung, die Datenintegration und die dabei gefundenen technischen Probleme.
- `Monatlicher Preis- und Benchmark-Abgleich_2` entwickelt daraus die fachliche Spezifikation, führt einen Datenqualitäts-Review durch, präzisiert die Benchmark- und Identitätsregeln und beschreibt den produktionsfähigen Automationsauftrag.

Version `_2` ist der führende Chat. Version `_1` wurde als JSON exportiert, unverändert archiviert und nach erfolgreicher Prüfung archiviert.

## 1. Zielbild

Die monatliche Aufgabe soll eine Excel-Tabelle aktualisieren, die:

- extern verfügbare Modelle, insbesondere OpenRouter-Modelle, bis zu einer mittleren Größe und Preisklasse erfasst,
- Modelle an der Pareto-Grenze von Intelligenz, Agentic Coding und Kosten sichtbar macht,
- Preise je Anbieter und Modellvariante ausweist,
- lokale, in LM Studio installierte Hauptmodelle einbezieht,
- Benchmarks und Preise nur bei verifizierter Modellidentität zusammenführt,
- fehlende oder nicht vergleichbare Werte ausdrücklich als `unverified` beziehungsweise `stale` behandelt,
- die bestehende Excel-Struktur und Formatierung erhält.

Die zentrale fachliche Vorgabe lautet: Fehlende Daten dürfen nicht durch Schätzungen, Fuzzy-Matches, Nullwerte oder Werte anderer Modellvarianten ersetzt werden.

## 2. Datenquellen und Prioritäten

| Bereich | Primäre Quelle | Fallback oder Ergänzung |
|---|---|---|
| Artificial-Analysis-Benchmarks | Artificial-Analysis-JSON-API | OpenRouter-Benchmark-API mit `source=artificial-analysis` |
| OpenRouter-Preise und Modellkatalog | OpenRouter `/api/v1/models` mit `OPENROUTER_API_KEY` | keine unsichere Ersatzquelle |
| OpenRouter-Benchmarkdaten | OpenRouter `/api/v1/benchmarks` mit `OPENROUTER_MANAGEMENT_KEY` | nur bei verfügbarer Management-Authentifizierung |
| Lokale Modelle | LM-Studio-Bestand über den vorgesehenen Benchmark-Skill | keine manuelle Modellliste |
| Fehlende Benchmarks | Hugging-Face-MCP beziehungsweise Open LLM Leaderboard v2 | nur mit klarer HF-Provenienz und passendem Modell |
| Preise | OpenCode Zen/Go und OpenRouter | jeweils getrennte Provider-Spalten |

Wichtig ist die Trennung zwischen:

- `benchmark_source`: Ursprung des Benchmarks,
- `transport_source`: technischer Abrufweg.

Wenn Artificial-Analysis-Daten über OpenRouter abgerufen werden, bleibt Artificial Analysis die Benchmarkquelle. OpenRouter ist in diesem Fall nur der Transportweg.

## 3. Artificial-Analysis-Design

Artificial Analysis wurde von einem Web-Scraping-Ansatz auf die offizielle JSON-API umgestellt.

Die Automation soll:

- alle API-Seiten laden,
- `has_more` korrekt auswerten,
- eindeutige Modell-IDs und Datensatzanzahl prüfen,
- Schema und Indexversion validieren,
- Snapshot, Abrufzeitpunkt, URL und Hash dokumentieren,
- den API-Key ausschließlich aus `ARTIFICIAL_ANALYSIS_API_KEY` beziehen,
- niemals den Schlüssel oder Authorization-Header protokollieren.

Die drei zusammengesetzten Artificial-Analysis-Gruppen haben Vorrang:

1. Intelligence Index
2. Coding Index
3. Agentic Index

Diese Gruppen bestehen aus mehreren Einzelbenchmarks. Bei Konflikten oder unvollständiger Abdeckung gelten die AA-Kompositindices als führende Evidenz gegenüber Einzeltests aus anderen Quellen.

## 4. Benchmark-Konformität

Knowledge-Indices sind für die gewünschte Tabelle nicht erforderlich und können entfallen.

Für Mathematik wurden die Prioritäten verschärft:

- MATH-500 als eigenständiger, strenger Reasoning-Benchmark,
- AIME 2025 beziehungsweise 2026, sofern die Quelle diese Version anbietet,
- GPQA Diamond nur ergänzend und bedingt,
- einfache ältere Tests wie GSM8K nicht als entscheidendes Mathematikkriterium.

Für Hugging Face ist ausdrücklich das MATH-Level-5-Subset des Open LLM Leaderboard v2 zu verwenden. Das gesamte MATH-Dataset gilt als zu leicht für die gewünschte Differenzierung.

AIME wird als Frontier-Indikator für sehr hohe mathematische Kompetenz behandelt. Der konkrete Datensatzname und das Jahr müssen immer exakt aus der Quelle übernommen werden; es darf nicht stillschweigend zwischen AIME-Versionen umetikettiert werden.

Die Konsequenz ist:

- AA-Kompositindices werden bevorzugt,
- Einzelbenchmarks bleiben quellen- und versionsgebunden,
- nicht vergleichbare Benchmarks werden nicht in eine gemeinsame Rangfolge gezwungen,
- fehlende MATH-/AIME-/GPQA-Werte bleiben `unverified`.

## 5. Modellidentität

Die Modellidentität ist die wichtigste Join-Bedingung für Preise und Benchmarks.

Es gilt:

- exakte Provider-ID,
- exakter Modellname,
- exakte Variante,
- Release- oder Snapshot-Bezug,
- Reasoning- beziehungsweise Effort-Variante,
- Quantisierung und Format bei lokalen Modellen,
- Kontextlänge, sofern sie Teil der angebotenen Modellvariante ist.

Die im Projekt vorgesehenen Identitätsfunktionen aus `src/model_identity.py` sind maßgeblich:

- `build_model_identity`
- `decompose_model_identity`
- `canonicalize_source_identity`
- `same_model_identity`
- `resolve_registry_match`

Nicht zulässig sind:

- Fuzzy-Matching,
- Übertragung eines Basispreises auf `high`, `medium`, `low`, `max` oder `xhigh`,
- Übertragung eines Benchmarks auf eine andere Release- oder Effort-Variante,
- Zuordnung allein aufgrund ähnlicher Dateinamen,
- Vermischung verschiedener Quantisierungen oder Modellformate.

Bei Unsicherheit bleibt die Zeile erhalten, aber der jeweilige Wert wird `unverified` beziehungsweise aus dem Ranking ausgeschlossen.

## 6. Lokale LM-Studio-Modelle

Für den lokalen Bestand sollen nur selbständige Hauptmodelle berücksichtigt werden.

Es gibt keine zusätzliche manuelle Ausschlussliste. Stattdessen wird die bestehende Projektlogik verwendet:

- `src/benchmark_config.py`
- `is_registry_candidate`
- `is_support_file`
- `is_support_model_record`
- die dort definierte Blacklist- und Support-Datei-Logik

Damit werden beispielsweise Hilfsdateien, Adapter, Metadaten, Sidecars oder sonstige Support-Artefakte nicht fälschlich als eigenständige Modelle gezählt.

Für jedes lokale Modell sollen nach Möglichkeit dokumentiert werden:

- Publisher und Modellname,
- Quantisierung,
- Dateiformat,
- Kontextlänge,
- exakte LM-Studio- beziehungsweise GGUF-Identität,
- Prompt- und Sampling-Konfiguration,
- Tokens/s,
- Latenz,
- VRAM-Nutzung.

## 7. OpenRouter-Integration

OpenRouter wird in zwei getrennten Rollen verwendet.

### Preise und Modelle

Für Modellkatalog und Preise:

- `/api/v1/models`
- Authentifizierung über `OPENROUTER_API_KEY`

Diese Daten werden getrennt von OpenCode Zen/Go erfasst. Die Tabelle soll also keine OpenRouter-Preise mit OpenCode-Preisen vermischen.

### Benchmarks

Für Benchmarkdaten:

- `/api/v1/benchmarks`
- Authentifizierung über `OPENROUTER_MANAGEMENT_KEY`

Die vorgesehenen Abfragen für Artificial-Analysis-Daten lauten sinngemäß:

- `source=artificial-analysis&task_type=intelligence`
- `source=artificial-analysis&task_type=coding`
- `source=artificial-analysis&task_type=agentic`

Der erfolgreiche Test der Management-Schnittstelle ergab beim damaligen Datenstand:

- Intelligence: 105 Modelle
- Coding: 148 Modelle
- Agentic: 104 Modelle
- jeweils eindeutige `model_permaslug`-Werte
- `meta.source = artificial-analysis`
- `meta.version = v1`
- `meta.as_of = 2026-09-30T12:00:56.392Z`

Damit ist OpenRouter als Rückfall-Transport für die AA-Benchmarkdaten technisch geeignet. OpenRouter-eigene Benchmarks werden separat mit eigener Quellenkennzeichnung geführt.

Dokumentierte OpenRouter-Referenzen:

- [OpenRouter Benchmark-Rankings](https://openrouter.ai/rankings#benchmarks)
- [OpenRouter Agentic Rankings](https://openrouter.ai/rankings?benchmark=agentic#benchmarks)
- [OpenRouter Workspace Tools](https://openrouter.ai/workspaces/default/tools)
- [OpenRouter Benchmark-API](https://openrouter.ai/docs/api/api-reference/benchmarks/list-benchmarks)

## 8. Hugging-Face-Fallback

Hugging Face wird nur verwendet, wenn:

1. kein passender AA-Kompositindex vorhanden ist,
2. kein passender OpenRouter-Transportwert vorliegt,
3. die Modellidentität eindeutig aufgelöst werden kann,
4. der verwendete Benchmark fachlich kompatibel ist.

Für Mathematik ist bevorzugt das MATH-Level-5-Subset zu verwenden. HF-Werte werden mit eigener Quelle, Dataset-/Subset-Namen, Version und Abrufzeitpunkt gespeichert. Sie ersetzen keine vorhandenen AA-Kompositindices.

## 9. Kosten- und Pareto-Logik

Die Excel-Tabelle soll nicht nur Rohpreise zeigen, sondern Kosten je Aufgabe ableiten.

Dafür werden explizite Kostenprofile verwendet, zum Beispiel für:

- kurze Coding-Aufgabe,
- mittlere Agentic-Coding-Aufgabe,
- längere Reasoning-Aufgabe,
- unterschiedliche Input-/Output-Token-Verhältnisse,
- Cache- beziehungsweise Batch-Varianten, sofern eindeutig dokumentiert.

Die Kostenformeln müssen nachvollziehbar sein. Opaque Konstanten wie frühere pauschale Faktoren dürfen nicht verwendet werden.

Ein Modell darf nur in einer Pareto-Auswertung erscheinen, wenn die verglichenen Modelle:

- dieselbe Benchmarkdimension besitzen,
- eine vergleichbare Kostenbasis haben,
- dieselbe oder kompatible Modellvariante repräsentieren,
- keine wesentlichen Werte aus unbestätigten Fallbacks enthalten.

Fehlende Werte werden nicht zu `0` gesetzt.

## 10. Workbook-Workflow

Der sichere Aktualisierungsprozess besteht aus:

1. Originalarbeitsmappe identifizieren.
2. Byte-identisches Backup anlegen.
3. Separate Arbeitskopie erstellen.
4. Datenquellen und Snapshots abrufen.
5. Nur verifizierte Werte in die Arbeitskopie übernehmen.
6. Nicht aktualisierbare Werte als `unverified`, `stale` oder `not updated` belassen.
7. Arbeitsmappe mit `openpyxl` erneut öffnen.
8. Formeln, Zelltypen und Struktur prüfen.
9. ZIP-Integrität prüfen.
10. LibreOffice-Rendering beziehungsweise PDF-/PNG-Ausgabe prüfen.
11. Erst nach erfolgreicher Prüfung die Arbeitskopie als Ergebnis verwenden.

Die bestehende Layout- und Formelerhaltung ist Bestandteil des Designs. Das Original wird nicht überschrieben.

## 11. Differenziertes Gate-Modell

Die frühere sehr lange Liste vollständig blockierender Bedingungen wurde in drei Ebenen aufgeteilt.

### Gesamt-Run-Gates

Diese stoppen die Veröffentlichung des gesamten Ergebnisses:

- Backup fehlt oder ist nicht byte-identisch,
- Workbook kann nicht geöffnet werden,
- ZIP-Struktur ist beschädigt,
- neue Formel- oder Strukturfehler,
- Geheimnisleck,
- mehrdeutige Modelljoins,
- keine belastbare AA-Grundlage,
- Arbeitskopie nicht reproduzierbar prüfbar.

### Abschnitts-Gates

Diese blockieren nur den jeweils betroffenen Abschnitt:

- OpenRouter-Preisabruf fehlgeschlagen,
- OpenRouter-Management-API nicht verfügbar,
- LM-Studio-Inventar nicht lesbar,
- Hugging-Face-Fallback fehlgeschlagen,
- einzelne Benchmarkfamilie nicht verfügbar.

In diesen Fällen bleiben sichere Bereiche erhalten. Der Lauf wird als `PARTIAL_SUCCESS` gekennzeichnet; bestehende Werte werden nicht gelöscht.

### Zeilen- und Ranking-Regeln

Diese führen nicht zum Abbruch:

- einzelnes Modell ohne exakte Identität,
- fehlender MATH-/AIME-/GPQA-Wert,
- fehlender Preis,
- nicht vergleichbare Cache- oder Effort-Variante,
- unvollständige Benchmarkabdeckung.

Die betroffene Zeile bleibt sichtbar, wird aber aus dem betroffenen Ranking ausgeschlossen und als `unverified` markiert.

Vorgesehene Laufstatus:

- `SUCCESS`
- `PARTIAL_SUCCESS`
- `NO_UPDATE`
- `FAILED`

Eine nicht verfügbare visuelle LibreOffice-Prüfung führt grundsätzlich zu `qa_pending`; ein vollständiger `SUCCESS`-Status setzt die Renderprüfung voraus.

## 12. Praktischer Stand aus Chat `_1`

Im praktischen Arbeitslauf wurden unter anderem folgende Ergebnisse dokumentiert:

- 58 AA-Varianten mit Intelligence Index über dem damaligen Schwellenwert,
- 15 öffentliche OpenRouter-Free-Modelle,
- insgesamt 73 deduplizierte Vergleichszeilen in der Arbeitskopie,
- 43 verifizierte OpenCode-Zen-Preiszeilen,
- 40 exakt zugeordnete AA-Coding-Werte,
- 34 exakt zugeordnete AA-Agentic-Werte,
- 4 zusätzliche exakte OpenRouter-Benchmarkzuordnungen,
- weitere Zeilen blieben bewusst `unverified`, wenn Release, Variante oder Effort nicht exakt übereinstimmten.

Die Arbeitskopie wurde wegen einer Dateisperre als separate `_aktualisiert`-Datei erzeugt. Die ursprüngliche Arbeitsmappe und ihr Backup blieben erhalten.

## 13. Aktueller Konsolidierungsstand

Die beiden Chatverläufe wurden wie folgt behandelt:

- `_1` und `_2` wurden als JSON-Snapshots exportiert.
- Die Originalverläufe wurden nicht verändert.
- `_2` wurde als führender Chat festgelegt.
- `_1` wurde nach erfolgreicher Prüfung archiviert.
- Ein Übergabe- und Konsolidierungsbericht wurde erstellt.

Relevante Dateien (Herkunftspfade unter `$HOME`; die beiden Exporte und der Bericht liegen im Projekt unter `docs/Chat-Konsolidierung-2026-10-13/`):

- [Konsolidierungsbericht.md](Chat-Konsolidierung-2026-10-13/Konsolidierungsbericht.md)
- Export von Chat `_1`: `Chat-Konsolidierung-2026-10-13/Monatlicher Preis- und Benchmark-Abgleich_1.export.json`
- Export von Chat `_2`: `Chat-Konsolidierung-2026-10-13/Monatlicher Preis- und Benchmark-Abgleich_2.export.json`
- Damaliger Automationsauftrag (historisch): `$HOME\.codex\automations\monatlicher-preis-und-benchmark-abgleich\memory.md`
- Arbeitskopie der Excel-Datei (damals): `$HOME\Python-Projekte\Benchmarks\Doku-intern\Preisvergleich OpenCode Go+Zen, Marktplätze_Arbeitskopie_20261010_aktualisiert.xlsx`
- Originale Excel-Datei (damals): `$HOME\Python-Projekte\Benchmarks\Doku-intern\Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx`

Die Konsolidierung selbst hat die Excel-Dateien nicht verändert. Das Original und das byte-identische Backup wurden erfolgreich geöffnet, auf ZIP-Integrität geprüft und auf Formel- beziehungsweise Strukturfehler untersucht. Die Arbeitskopie ist davon getrennt und enthält die dokumentierten Aktualisierungen.

Der wesentliche Design-Kern lautet damit:

> Exakte Modellidentität, AA-Kompositindices als führende Benchmarkbasis, OpenRouter als Preisquelle und als AA-Fallback-Transport, lokale LM-Studio-Hauptmodelle ohne zusätzliche Ausschlüsse, quellengetrennte Fallbacks, nachvollziehbare Kostenprofile und differenzierte statt pauschal blockierende Qualitätsgates.

::inbox-item{title="Zusammenfassung beider Chatverläufe" summary="Die beiden Verläufe wurden nach Zielbild, Datenquellen, Modellidentität, Benchmarkprioritäten, OpenRouter/AA-Fallback, lokalen LM-Studio-Modellen, Kostenlogik, Workbook-Workflow und differenzierten Qualitätsgates zusammengefasst."}