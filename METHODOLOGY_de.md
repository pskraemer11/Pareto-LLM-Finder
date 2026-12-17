# Methodik – Wöchentlicher Preis- und Benchmark-Abgleich

English: [METHODOLOGY.md](METHODOLOGY.md)

Dieses Dokument beschreibt die fachlich-methodische Systematik des Projekts: woher die Daten kommen, wie Modelle zugeordnet werden, wie Kosten je Aufgabe gerechnet werden, wie die Pareto-Auswahl entsteht und welche Prüfungen einen Lauf abgrenzen. Es ergänzt das [README_de.md](README_de.md) (Einstieg, Installation, Betrieb) und die operative Policy [skills/monthly-price-benchmark-workbook/references/policy.md](skills/monthly-price-benchmark-workbook/references/policy.md) dort, wo eine Begründung oder eine Abgrenzung nötig ist; Regeln werden nicht aus Policy oder Skill kopiert, sondern verlinkt.

Stand und Entscheidungen einzelner Läufe stehen im [CHANGELOG.md](CHANGELOG.md) (was geändert wurde), in [automation/memory.md](automation/memory.md) (Laufnachweise) und in `docs/adr/` (dauerhafte Entscheidungen). Die lokalen Projektakten `PLANUNG.md`, `MEMORIES.md` und `PROJECT_MANIFEST.md` sind gitignored und nicht Teil des veröffentlichten Repositories.

## 1. Datenquellen und Erhebung

| Quelle                     | Bezug                                                             | Rolle im Abgleich                                           |
| -------------------------- | ----------------------------------------------------------------- | ----------------------------------------------------------- |
| Artificial Analysis, Free  | `https://artificialanalysis.ai/api/v2/language/models/free`       | Einzige Benchmarkquelle; nur der Intelligence Index         |
| API                        |                                                                   |                                                             |
| OpenRouter-Katalog         | `https://openrouter.ai/api/v1/models?max_price=2`                 | Modell-IDs und Preise; Deckung im Abschnitt „Identität und  |
| ↳                          |                                                                   | Matching“                                                   |
| OpenRouter Explorer-CSVs   | Exporte unter `data/OpenRouter/`                                  | Token- und Kostenprofile je Monat, Modell und Variante      |
| OpenRouter-Analytics-API   | `POST https://openrouter.ai/api/v1/analytics/query`, Metrik       | Request-Zahlen für das request-gewichtete Profil (optional, |
| ↳                          | `request_count`                                                   | nur mit `--fetch-requests`)                                 |
| LM-Studio-Inventur         | `automation/list-models.ps1`                                      | Getrennte lokale Inventurdateien; der Refresh liest sie     |
| ↳                          |                                                                   | nicht und lässt den lokalen Bereich unverändert             |
| ↳                          |                                                                   | (`not updated`)                                             |

- **Artificial Analysis:** Der Free-Tier-Endpunkt wird vollständig gelesen (alle Seiten, bis `has_more` falsch ist). Verwendet wird ausschließlich der Intelligence Index. Coding- und Agentic-Index veröffentlicht Artificial Analysis nicht mehr; beide Felder sind dauerhaft `null` und werden aus keinem Transport angefordert. Der Intelligence Index enthält bereits einen stark gewichteten Agentic-Coding-Anteil.
- **OpenRouter-Katalog:** Der Abruf erfolgt ungefiltert bis auf den Preisdeckel `max_price=2` (Prompt-Preis höchstens 2 USD je 1 Mio. Tokens, Entscheidung vom 11.12.2026). Es werden weder `category=programming` noch `zdr=true` übergeben. „Safe Data Retention“ ist eine Konto-/Guardrail-Einstellung des Nutzers, kein Katalogfilter; ein erfundener API-Parameter wird nicht verwendet. Der Deckel begrenzt das Universum aller Pareto-Aussagen (siehe Abschnitt 2 und 4).
- **Explorer-CSVs und Request-Profil:** Aktivitäts- und Kostenexporte werden monatsweise ausgewertet. Die Kosten-CSV speichert Dezimalwerte in zwei getrennten Spalten mit Apostrophen (z. B. `'0` plus `003618'` ergibt `0,003618`); ein naiver `float()`-Zugriff lieferte 0 und ist deshalb nicht zulässig. Das Profil wird gegen den vom Nutzer genannten Gesamtbetrag von 116 USD abgeglichen (Ergebnis der Auswertung vom 11.12.2026: 116,154197 USD; die Differenz wird berichtet, nicht erzwungen). Optional liefert `analysis/openrouter_explorer_profile.py --fetch-requests` die Request-Zahlen je Monat/Modell/Variante; das Profil ist dann request-gewichtet, sonst token-gewichtet. Join-Coverage wird im Bericht ausgewiesen.
- **LM-Studio-Inventur:** `automation/list-models.ps1` erzeugt `gguf-liste.txt`, `model-list.json` und `artificial-analysis-models.json` im per Parameter `-ModelsRoot` gesetzten Ordner (der Skript-Standard ist ein maschinenspezifisches Modellverzeichnis außerhalb des Repositories; für eine andere Umgebung ausdrücklich setzen). Das Skript meldet die Quelle (`lms`, `api` oder `derived-from-filesystem`) im Inventurbericht. Sie ist ein getrennter manueller Schritt außerhalb des unbeaufsichtigten Wochenlaufs: `automation/monthly-prompt.md` ruft das Skript nicht auf, weil seine Ausgaben außerhalb des Projektordners geschrieben werden. GUI und Daemon (llmster) laufen nicht gleichzeitig. `automation/refresh_workbook.py` liest diese Dateien nicht: jeder Refresh behält den bisherigen lokalen Bereich und setzt den Status `not updated`.
- **Offline und Fallbacks:** Mit `--offline` liest `automation/refresh_workbook.py` die neuesten lokalen Snapshots aus `data/` und sendet keine HTTP-Anfragen. In einem Live-Lauf bricht ein Abruffehler (fehlender Schlüssel, HTTP-/JSON-Fehler, ungültige Daten) den direkten Refresh mit einer Exception ab; er fällt nicht automatisch zurück und erzeugt keine Teilabdeckung. Eine fertige Arbeitsmappe braucht dann einen getrennten manuellen Lauf mit `--offline` gegen vorhandene Snapshots. Fehlende oder nicht vergleichbare Werte bleiben leer (`unverified`, `stale`, `not updated`); die Null kommt nur als echter Preis eines ausdrücklich kostenlosen Modells vor.
- **Snapshots und Provenienz:** Jeder abgerufene Datensatz wird als Snapshot unter `data/` abgelegt (lokal und gitignored, private Daten; bei Artificial Analysis mit Endpunkt, Abrufzeit, Seitenzahl, Datensatzanzahl und SHA-256). Jedes übernommene Feld behält Quelle, Abrufzeitpunkt und Match-Art; Benchmarkquelle und Abrufnachweis bleiben getrennt.

### Zur Rolle von `external/benchmarks`

Das Benchmarks-Projekt liegt lokal unter `external/benchmarks` und ist nicht mehr als Git-Submodul eingebunden (entfernt am 17.12.2026 vor der Veröffentlichung); der Ordner ist gitignored und nicht Teil des Repositories. Die aktive Identitäts- und Matching-Logik liegt in `automation/refresh_workbook.py` (eigene Funktionen `model_identity_key`, `aa_identity`, `or_identity` u. a.); kein aktives Skript importiert den lokalen Checkout, der Refresh braucht ihn nicht. Die Übernahme der früheren Submodul-Logik wurde am 11.12.2026 ausdrücklich verworfen (siehe [CHANGELOG.md](CHANGELOG.md) und die lokale Projektakte `PLANUNG.md` §8, nicht versioniert). Policy-, Skill- und Manifest-Texte folgen dem Code seit 17.12.2026 wieder.

## 2. Identität und Matching

Der Join von Artificial Analysis und OpenRouter erfolgt über die **exakte Modellidentität**. Es gibt kein Fuzzy-Matching, keine Familien- oder Basispreis-Vererbung. Identität umfasst Anbieter, Modellbasis, Version, Annex/Release, Reasoning-Effort und Kontextvariante; Provider-ID, Release-Variante, Effort, Kontext, Quantisierung und Format bleiben getrennt.

Normalisierung im Code (`automation/refresh_workbook.py`):

- Generische Tokens werden entfernt (u. a. `latest`, `preview`, `free`, `model`, `models`, `chat`, `instruct`, `instruction`, `it`); `it` ist generisch, damit z. B. Gemma-`-it`-Varianten denselben Basisnamen ergeben.
- `non-reasoning` und `non-thinking` werden als ein Token gelesen (Effort `none`); aus dem effort wird kein Rest-`non` im Identitätsschlüssel. Effort-Aliase (`minimal`/`minimum` → `min`, `medium`/`med` → `medium`, `thinking`/`reasoning` → `reasoning` usw.) stehen in `EFFORT_ALIASES`.
- Der OpenRouter-Effort wird aus dem ID-Tail bzw. dem Canonical-Slug abgeleitet, nicht aus dem Anzeigenamen (ein Firmenname wie „Thinking Machines“ ist kein Reasoning-Effort).
- Provider- und Trailing-`0`-Fallbacks (z. B. AA-Name ohne Creator-Token oder `mistral-large-4` gegen `mistral-large-4-0`) laufen nur als Fallback mit Eindeutigkeits-Guard: genau eine distinct OpenRouter-ID, sonst fail-closed ohne Zuordnung.
- Qwen-Max-Ausnahme: Bei Qwen-Modellen (Qwen3.x/Qwen4) ist `Max` der Produktname, kein Reasoning-Effort; ein zusätzlich genanntes Effort in Klammern (High/Xhigh/Non-reasoning) gilt weiterhin. Bei anderen Modellen bleibt `max` ein Effort.
- Variantensuffixe nach dem Doppelpunkt werden nicht auf „plain“ gefaltet: `:free` und die Plain-Variante desselben Modells bleiben getrennte Gruppen (wie `:tee`), damit die 0-USD-Variante nicht von der bezahlten Variante verdrängt wird.
- OpenRouter-Modelle werden unter dem Canonical-Slug **und** unter dem ID-Tail indexiert; die Short-Context-Gruppierung trennt nach ID-Variante. Lange-Kontext-Marker (`:extended`, `:long`, `-long-context` u. a. in `LONG_CONTEXT_MARKERS`) werden als eigene Varianten geführt.

AA-Zeilen ohne exakten OpenRouter-Preis bleiben sichtbar (AA-only-Zeilen mit leeren Kostenfeldern); es wird nichts geschätzt. Der Preisdeckel `max_price=2` begrenzt das Katalog-Universum: Modelle über dem Deckel sind nicht im Abgleich, und jede Pareto-Aussage gilt nur für dieses Universum. Die Fußnote im Blatt `Vergleich Marktplätze` sagt das ausdrücklich.

## 3. Kennzahlen und Task-Kosten

Preise kommen von OpenRouter als USD je Token und werden je 1 Mio. Tokens in den Spalten getrennt ausgewiesen: Input, Cached Read, Cached Write und Output. Die Task-Kosten sind eine gewichtete Summe über ein empirisches Aufgabenprofil, in dem ohne-Cache- und mit-Cache-Aufgaben getrennt mit ihren Anteilen gewichtet werden. Tokenrelationen aus den Logs werden nicht stillschweigend in Preisfaktoren umgerechnet; jede verwendete Relation ist im Blatt `Kostenprofil OpenRouter` mit Zeitraum, Stichprobe, Aufgabenmix, Einheiten und Erneuerungsregel dokumentiert.

| Preisbestandteil | Spalte in `Vergleich Marktplätze` | Anmerkung                                                                                        |
| ---------------- | --------------------------------- | ------------------------------------------------------------------------------------------------ |
| Input            | `OpenRouter Input $/1M`           | Preis je 1 Mio. uncached Input-Tokens                                                            |
| Cached Read      | `OpenRouter Cached Read $/1M`     | Gelesene Cache-Tokens; fehlt der Preis bei bezahlten Modellen, bleibt die Zeile ohne Task-Kosten |
| Cached Write     | `OpenRouter Cached Write $/1M`    | Geschriebene Cache-Tokens; bei ausdrücklich kostenlosen Modellen 0                               |
| Output           | `OpenRouter Output $/1M`          | Preis je 1 Mio. Output-Tokens                                                                    |

- Einzige Rechenstelle ist `weighted_task_cost(input, output, cache_read, profile_ws)` in `automation/refresh_workbook.py`. Die sichtbare Blatt-Formel `weighted_formula` spiegelt dieselbe Rechnung; Diagramm und Tabelle nutzen denselben Kern, statt eigenständig nachzurechnen.
- Profil-Guard: Die Pflichtzellen des Kostenprofils (`C8`, `C9`, `E8`, `G8`, `E9`, `F9`, `G9`) müssen numerisch gefüllt sein. Fehlt ein Wert, liefert die Funktion kein Ergebnis (Leerzelle), und das Diagramm wird mit sichtbarer Notiz übersprungen statt mit einer Exception abzubrechen.
- Gerechnet wird pro 1 Mio. Tokens (`/1_000_000` in der Funktion); die Eingangsgrößen sind die Preise in USD je 1 Mio. Tokens, die Profilparameter sind Tokenanteile je Aufgabe.
- **Free-Preisregel:** Sind Prompt- und Output-Preis exakt 0 (ausdrücklich kostenloses Modell, z. B. mit `:free`-Identität), sind auch Cache-Read- und Cache-Write-Preis 0, wenn die API keine Cache-Felder liefert; die Task-Kosten sind dann 0. Ein bezahltes Modell mit fehlendem Cache-Preis bleibt dagegen ohne Task-Kosten (`unverified`). Es wird nie geschätzt.
- Sichtbare Formelzellen speichern keine Ergebnis-Caches. Die Mappe setzt `fullCalcOnLoad`/`forceFullCalc`, sodass Calc/Excel Formelwerte beim Öffnen selbst berechnet; openpyxl allein rechnet nicht. Nur die versteckten Diagramm-Hilfszellen erhalten gespeicherte Ergebnis-Caches (`add_chart_formula_result_caches`).

### Taskprofil und Kostenformel

Das empirische Taskprofil wird aus den OpenRouter-Explorer-CSV-Exporten request-gewichtet (Zeitraum 2026-07-01 bis 2026-12-01; Logquelle `explorer_total_costs_2026-06-30_2026-12-10.csv`, 70 Zeilen, `cost_total` 116,154197 USD). Von 37.399 zugeordneten Requests entfallen 445 (1,19 %) auf Aufgaben ohne Cache und 36.954 (98,81 %) auf Aufgaben mit Cache:

| Profil     | Requests | Aufgabenanteil | Uncached Input (E) | Cache-Read (F) | Output (G) | Cache-Anteil am Prompt | Ist-Kosten je Aufgabe (H) |
| ---------- | -------: | -------------- | -----------------: | -------------: | ---------: | ---------------------: | ------------------------: |
| Ohne Cache | 445      | 1,19 % (C8)    | 1.031,1            | 0              | 13,6       | 0 %                    | 0,000320 USD              |
| Mit Cache  | 36.954   | 98,81 % (C9)   | 6.014,6            | 141.194,3      | 488,5      | 95,91 %                | 0,002582 USD              |

Die Anteile in den Zellen `C8`/`C9` sind 0,011899 und 0,988101. Im Cache-Profil stehen 23,48-mal so viele Cache-Read-Tokens wie uncached Input-Tokens gegenüber; der Cache-Anteil an den Prompt-Tokens (Uncached Input + Cache-Read) beträgt 95,91 %, der Uncached-Anteil 4,09 %. Über alle Requests summiert der Bericht rund 5,52 Mrd. Prompt-Tokens (95,6 % Cache, 241,2 Mio. uncached) und rund 18,5 Mio. Completion-Tokens. Output hat eine deutlich kleinere Tokenzahl als Input und Cache-Read, bleibt aber preislich relevant.

Die Kosten je Aufgabe für einen Preisvektor (`P_in`, `P_out`, `P_cache_read` in USD je 1 Mio. Tokens) lautet:

```text
Kosten/Aufgabe = C8 · (E8 · P_in + G8 · P_out) / 1.000.000
               + C9 · (E9 · P_in + F9 · P_cache_read + G9 · P_out) / 1.000.000
```

Dabei sind `C8`/`C9` die Aufgabenanteile und `E`/`F`/`G` die mittleren Tokens je Aufgabe aus `Kostenprofil OpenRouter` (Zellen `C8`, `C9`, `E8`, `G8`, `E9`, `F9`, `G9`). `weighted_task_cost` und die sichtbare Blattformel `weighted_formula` setzen genau diese Summe um. Der Cached-Write-Preis (Spalte H) wird derzeit nicht in die Task-Kosten eingerechnet, weil das Profil keine Cache-Write-Tokenmenge führt; er bleibt als Preisangabe erhalten.

Für die Pareto-Relation Intelligence/Task-Kosten ist der Nenner Task-Kosten damit genauso maßgeblich wie der Zähler Intelligence: Ein niedrigerer Input-Preis allein senkt die Task-Kosten nicht zwangsläufig, wenn Output- oder Cache-Read-Preise höher sind und das Nutzungsprofil viele Cache-Tokens enthält.

## 4. Pareto-Methode

Die Pareto-Grenze wird einmal in der gemeinsamen Funktion `pareto_frontier` für Tabelle und Diagramm gebildet. Die Aussage bewertet die Relation Intelligence-Score/Task-Kosten; beide Seiten sind gleichrangig, und die Task-Kosten folgen dem Tokenprofil aus Abschnitt 3, nicht dem Input-Preis allein. Nur Zeilen mit vergleichbarer Benchmark- und Preis-Evidenz sind Kandidaten. Seit dem 14.12.2026 (Nutzerentscheid, [CHANGELOG.md](CHANGELOG.md)) gibt es zwei Gruppen:

| Gruppe           | Bedingung                            | Markierung                                          | Diagramm                              |
| ---------------- | ------------------------------------ | --------------------------------------------------- | ------------------------------------- |
| Bezahlte Modelle | Prompt- oder Output-Preis > 0 USD    | `JA`, Zeile grün                                    | Linie aus allen Grenzpunkten          |
| Free-Modelle     | Prompt- und Output-Preis exakt 0 USD | nur die höchste Intelligence: `JA (Free)`, hellblau | Oranger Einzelpunkt, kein Linienpunkt |

Grund für die Trennung: Das beste Free-Modell (Task-Kosten 0) lag zuvor auf der gemeinsamen Grenze und verdrängte bezahlte Modelle (nur drei Punkte); Free-Modelle wechseln bei OpenRouter zudem oft schneller als im Wochenturnus.

- Achsen: X = OpenRouter-Task-Kosten (im Diagramm als USD × 1000 dargestellt, Spalte `OR Task-Kosten × 1000`), Y = Intelligence Index.
- Steuerzellen in Zeile 4 des Diagrammblatts (gelb): `C4` = X min, `E4` = X max, `G4` = Y min, `I4` = Y max. Die Achse folgt `E4` nach oben; die Untergrenze ist `MAX(E4, größtes bezahltes Pareto-X)`, damit die Pareto-Linie vollständig sichtbar bleibt. Kleinere `E4`-Werte filtern nur die übrigen Modellpunkte.
- Pareto-Punkte, ihre Beschriftungen und der Free-Einzelpunkt werden unabhängig vom Achsenfenster immer gezeichnet; der Free-Marker ist größer als die Hauptserien-Marker, damit er in Calc nicht von der Hauptserie überdeckt wird.

## 5. Workbook-Aufbau

Die Arbeitsmappe (Ablage `workbook/`, Namensschema und Backups siehe [README_de.md](README_de.md)) enthält u. a.:

| Blatt                          | Inhalt                                                                                                                      |
| ------------------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| `Vergleich Marktplätze`        | Die eine gemeinsame Tabelle (A–W): AA Intelligence plus OpenRouter Input-, Cache-Read-, Cache-Write-, Output- und           |
| ↳                              | Task-Kosten; Pareto-Spalte J                                                                                                |
| `AA Intelligence vs OR Kosten` | XY-Diagramm (Intelligence gegen Task-Kosten × 1000) mit Pareto-Linie, Free-Einzelpunkt und versteckten Hilfsspalten;        |
| ↳                              | Steuerzellen Zeile 4 (`C4`/`E4`/`G4`/`I4`)                                                                                  |
| `Kostenprofil OpenRouter`      | Empirische Aufgabenprofile (ohne/mit Cache), Logquelle und Pflichtzellen des Profil-Guards                                  |
| `Datenquellen`                 | Quellen, Endpunkte, Abrufzeitpunkte, Snapshot-Nachweise und Statusvermerke                                                  |
| `LM Studio Status`             | Status des lokalen Bestands; der Refresh liest keine Inventurdateien und markiert den lokalen Bereich stets mit             |
| ↳                              | `not updated`                                                                                                               |
| weitere historische Blätter    | Ältere Bereiche wie `whichllm - local Bench`; der Refresh erhält sie (das lokale Blatt bekommt den Vermerk `not updated`)   |
| ↳                              | und erzeugt sie nicht neu                                                                                                   |

Spalten von `Vergleich Marktplätze` (Kopfzeile 4, Auszug über alle 23 Spalten A–W): Model/Variante, Modellidentität, AA Creator, AA Intelligence, OpenRouter Input $/1M, OpenRouter Output $/1M, OpenRouter Cached Read $/1M, OpenRouter Cached Write $/1M, OpenRouter Kosten/Aufgabe, Pareto (J), AA slug/ID, OpenRouter model ID, OpenRouter canonical slug, OpenRouter display name, OR Short Context, Identity match, Benchmark source, Price source, AA retrieved, OR retrieved, Release, Status, Notes. Wertspalten tragen die von der API belegten Preise; die Task-Kosten sind Formelspalten mit Verweis auf `Kostenprofil OpenRouter`. Pareto-Zeilen sind farbig hervorgehoben (bezahlte Grenze grün, Free-Sieger hellblau). Diagrammserien nutzen versteckte Hilfsspalten im Diagrammblatt, weil Calc Serien, die direkt auf Formelzellen zeigen, unzuverlässig importiert.

## 6. Qualität, Status und Gates

Statuswerte eines Laufs: `SUCCESS`, `PARTIAL_SUCCESS`, `NO_UPDATE`, `FAILED` (vom Agent-Ablauf im Memory-Eintrag festgehalten; der `status` im Wrapper-Datensatz ist nur der Prozessstatus des Exitcodes). Der direkte Refresh bricht bei einem Live-Abruffehler einer der beiden Quellen ab (siehe Abschnitt 1); eine fertige Arbeitsmappe braucht dann einen getrennten manuellen `--offline`-Start. Eine Lücke auf Zeilenebene (fehlender Preis, fehlende Benchmark-Evidenz) lässt die betroffene Zeile leer oder `unverified`; sie bricht den Refresh nicht ab. Die Gate-Semantik im Einzelnen steht in der [Policy](skills/monthly-price-benchmark-workbook/references/policy.md).

QA-Schritte nach jedem Refresh:

1. Mappe mit openpyxl erneut öffnen; Blattnamen, Zelltypen und Formeln prüfen, Fehlertoken (`#REF!`, `#DIV/0!` u. a.) scannen, ZIP-Integrität prüfen (`testzip()`).
2. Deterministischer Review mit `skills/monthly-price-benchmark-workbook/scripts/review_workbook.py` (`--workbook`, `--report`, optional `--freshness-days`; Version 1.2 prüft die aktuelle AA-Intelligence-only-Tabelle, Pflichtspalten, verbotene Altblätter/Spalten, Pareto-Werte/Fills, Abruf-Frische, Formelfehler und Snapshot-/Inventurmarker). Der Wochenprompt ruft ihn auf und nennt Verdikt und Befunde im Laufbericht.
3. Sichtprüfung: LibreOffice-Render der Mappe (Diagramm und Tabelle) ansehen; ist sie nicht möglich, Status `qa_pending` nennen statt die Prüfung als bestanden auszugeben.
4. Berichte und Laufnachweise unter `review/` ablegen; Snapshot-Hashes und Quellenzähler im Bericht nennen.

Schutzmechanismen in `automation/refresh_workbook.py`:

- **Same-Day-Schutz:** Zielmappe und Backup werden am selben Tag weiternummeriert (`_v2`, `_v3`, …); eine vorhandene Fassung wird nicht überschrieben.
- **Explizites `--output`:** Ein ausdrücklich angegebenes, bereits vorhandenes `--output` wird abgelehnt.
- **Backup:** Existiert der Backup-Pfad noch nicht (einschließlich des automatisch gewählten datierten Pfads), entsteht ein bytegleiches Backup der Quellmappe. Ein ausdrücklich übergebenes, bereits vorhandenes `--backup` bleibt unberührt und wird nicht geprüft; die Quellmappe selbst wird nie verändert.

Prüfmittel im Repo:

- `python -m ruff check .`, `python -m ruff format --check .`, `python -m pyright`, `python -m pytest -q` und `python scripts/check_text_hygiene.py` (laut `automation/monthly-prompt.md` und `AGENTS.md` nach jedem Lauf; die Werkzeuge sind in `requirements-ci.txt` gepinnt und in `pyproject.toml` konfiguriert).
- `python tools/check_manifest_hashes.py` prüft die SHA-256-Tabelle in der lokalen, nicht versionierten `PROJECT_MANIFEST.md`, sofern die Datei vorhanden ist; in einem frischen Klon und in der CI ohne die Datei wird der Nachweis übersprungen. Mit `--staged` kann die Tabelle gegen den Git-Index geprüft werden. Eine abweichende Tabelle blockiert lokal in `pre-commit` und `pre-push`, solange die Datei vorhanden ist.
- `python tools/check_monthly_run_status.py` liest `review/monthly-runs/` und `automation/memory.md` und meldet im JSON ein `evidence`-Feld (`run_record`, `memory` oder `none`), die Wochenfelder `expected_run_at`, `expected_week`, `expected_week_start`, `expected_week_end`, `process_status`, `run_status`, `run_id` und das `verdict` der Kalenderwoche (Montag–Sonntag, letzter fälliger Montag 14:00 Uhr Ortszeit). Datensätze und Memory-Einträge werden zeitlich zusammengeführt; der jüngste Lauf bestimmt das Ergebnis. Eine Laufdatei zählt nur mit gültigem, nicht in der Zukunft liegendem Zeitstempel ab dem fälligen Termin; ihr `status` ist der Prozessstatus des Wrappers, der fachliche Laufstatus kommt aus dem Memory-Eintrag mit derselben `Lauf-ID` (nur ein zeilenverankertes `Status:`-Feld zählt: `FAILED` → `failed`, `SUCCESS`/`PARTIAL_SUCCESS`/`NO_UPDATE` → `completed`, fehlender/nicht passender Status → `unknown`). Memory-Einträge brauchen Laufdatum und -uhrzeit (erstes Datumstoken der Überschrift, nicht in der Zukunft); ein Eintrag am Fälligkeitstag (Montag) verlangt eine Uhrzeit ab 14:00, sonst gilt er als unverifiziert und ergibt `unknown`. Ein unverifizierter Eintrag oder Datensatz, der jünger als der letzte belegte Lauf sein könnte, sowie Datensatz und Memory-Eintrag in derselben Minute ergeben ebenfalls `unknown`.

Hooks und Gates in den versionierten `.githooks/` (Aktivierung: `git config core.hooksPath .githooks` oder `pwsh -NoProfile -File scripts/enable-hooks.ps1`; Einzelheiten in [.githooks/README.md](.githooks/README.md)):

- `pre-commit` ist die gemeinsame Vorlage; sie blockiert Whitespace-Fehler, Geheimnis-Muster, verbotene E-Mail-Domains, Benutzerpfade und Schlüssel in neuen Zeilen, Ruff-Befunde und das in `.githooks/test-gate.conf` konfigurierte Test-Gate (Ruff-Format, Pyright, `scripts/check_text_hygiene.py`, actionlint, pytest -q); die projektlokalen `.local`-Adapter ergänzen die PowerShell-Prüfungen über `pre_commit.ps1` einschließlich der blockierenden Manifest-Hashes.
- `pre-push` blockiert Ruff-Befunde, Python-Syntaxfehler in `automation/` und `tools/` und eine abweichende SHA-256-Tabelle. `GITHOOKS_TEST_GATE=0` schaltet nur das gemeinsame Test-Gate ab, `GITHOOKS_LOCAL_GATE=0` nur das projektlokale PowerShell-Gate.
- GitHub-CI unter `.github/workflows/` spiegelt die Regeln: `tests.yml` (Ruff check und Format, Pyright, Manifest-Hashes, Text-Hygiene, pip-audit, pytest auf ubuntu-24.04 und windows-latest), `actionlint.yml`, `hook-regeln.yml`, `permission-guard.yml`, `dependency-review.yml` und `zizmor.yml`. Textdateien sind auf LF ohne BOM festgelegt (`.gitattributes`, `.editorconfig`, `scripts/check_text_hygiene.py`). `tools/githooks-test/testrun.sh` enthält die Verhaltensproben der Hooks.

## 7. Ablage, Versionierung und Archiv

Ausgabegrenzen (verbindlich, siehe `AGENTS.md` und Policy):

- Refresh-Läufe schreiben ausschließlich in diesen Projektordner: Arbeitskopien nach `workbook/`, Snapshots nach `data/`, Berichte und Laufprotokolle nach `review/`, Automationsgedächtnis nach `automation/`. Das getrennte lokale Inventurskript schreibt seine drei Dateien in den Ordner aus `-ModelsRoot` außerhalb des Repositories; es ist nicht Teil des Refreshs.
- Keine Veröffentlichung nach außen; kein Lesen, Schreiben oder Ändern unter `Documents`. Die Übergabe ist ein gesonderter Schritt.
- Das Benchmarks-Projekt (`external/benchmarks`) wird von hier nicht geschrieben; der lokale Checkout ist gitignored.

Versioniert werden Konfiguration, Skripte, Policy, Memory, Arbeitsmappen und Review-Berichte. Lokal und gitignored sind private Daten und Arbeitsordner (`data/`, `backups/`, `external/`) sowie die Projektakten (`MEMORIES.md`, `PLANUNG.md`, `PROJECT_MANIFEST.md`). Gitignored sind außerdem regenerierbare QA-Artefakte (Render-, Profil- und Cache-Ordner unter `review/`, `qa/`, `staging/`, `__pycache__/` u. a. sowie die Rohprotokolle `review/monthly-runs/*.log`); die Statusdateien und Berichte dazu bleiben versioniert (siehe `.gitignore` und [README_de.md](README_de.md)).

Überholte Fassungen liegen unter `archive/` und in `automation/archive/` (dort die historischen Codex-Skripte mit eigenem README); dort wird nichts gelöscht. `automation/memory.md` hält die Betriebspolicy und jeden Laufeintrag; `CHANGELOG.md` die Änderungen; `docs/adr/` die dauerhaften Entscheidungen. Die lokalen Projektakten `PLANUNG.md` (Planungsstand), `MEMORIES.md` (Sitzungsprotokoll) und `PROJECT_MANIFEST.md` (Prüfnachweis) bleiben gitignored.

## 8. Grenzen und bekannte Lücken

- **Lokale Inventur nicht übernommen:** `automation/list-models.ps1` schreibt seine Dateien in den Ordner aus `-ModelsRoot`, aber `refresh_workbook.py` liest sie nicht. Jeder Refresh behält den bisherigen lokalen Bereich und markiert ihn mit `not updated`. Die Anbindung der Inventur an die Arbeitsmappe ist ein offener Punkt.
- **Wochensnapshots:** Ist für eine Woche kein Live-Abruf möglich, bricht der direkte Refresh ab; ein getrennter `--offline`-Lauf nutzt die vorhandenen Snapshots aus `data/` (der Bericht nennt sie). Fehlende Wochen werden nicht rekonstruiert.
- **Kein planmäßiger Wächter:** Der externe Auslöser ist die Windows-Aufgabe; ohne gestarteten Rechner zur Terminzeit entsteht kein Lauf. Der Statusprüfer meldet das als `missing`.
- **`external/benchmarks` lokal:** Der frühere Submodul-Checkout ist lokal und gitignored; das Repository enthält seit 17.12.2026 kein Submodul mehr (ADR 0004). Der Refresh braucht ihn nicht.
- **Historische Codex-Konfiguration:** `automation/automation.toml` ist die frühere Codex-Automationskonfiguration. Sie ist kein aktiver Bestandteil des Wochenlaufs (der heute unter `automation/monthly-prompt.md`, `automation/start_monthly_run.ps1` und der Windows-Aufgabe läuft), bleibt aber als Nachweis im Repo. Offener Punkt: Sie soll später die Liste der Pareto-Modelle für die Codex-Konfigurationsdatei bereitstellen (`PLANUNG.md` §10.4, lokal); vorerst bleibt sie unverändert.
- **Keine Geheimnisse in Artefakten:** Alle Skripte lesen Schlüssel nur aus Umgebungsvariablen; keine Schlüssel, Token oder persönlichen Pfade in Snapshots, Berichten, Arbeitsmappen oder Logs.

## 9. Verweise und Quellen

- [README_de.md](README_de.md) – Überblick, Installation, Workflow, Schnittstellen.
- [CHANGELOG.md](CHANGELOG.md) – datierte Änderungsnachweise je Lauf.
- Lokale Projektakten (gitignored, nicht versioniert): `PLANUNG.md` (Zielbild, Entscheidungen, offene Punkte), `PROJECT_MANIFEST.md` (Struktur und SHA-256-Nachweis), `MEMORIES.md` (Sitzungs- und Entscheidungsprotokoll).
- [automation/memory.md](automation/memory.md) – Betriebspolicy und Laufnachweise; [automation/monthly-prompt.md](automation/monthly-prompt.md) ist die einzige Promptquelle des Laufs.
- [skills/monthly-price-benchmark-workbook/SKILL.md](skills/monthly-price-benchmark-workbook/SKILL.md) mit [Policy](skills/monthly-price-benchmark-workbook/references/policy.md) und Review-Skript unter `scripts/`.
- `docs/` – teils historischer Bestand, darunter das ursprüngliche Pflichtenheft `docs/Zusammenfassung Monatlicher Preis- und Benchmark-Abgleich.md`, die LM-Studio-Anleitung und die Abrechnungsreferenz; die aktuelle operative Kurzform steht in der Policy.
