# Review der Ergebnisdatei gegen das Pflichtenheft

Datum: 13.10.2026  
Geprüfte Datei: `$HOME\Documents\Computer+Handy\AI-Grundsatz_u_Prompting\Preise (Online)\Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx`  
SHA-256: `262EC7DCF0E4426821FE704C1C2DA1FD89CC4A9A1E8E27742E2C742C766AE524`

## Gesamturteil

Die Datei ist strukturell lesbar, aber noch nicht konform zum Pflichtenheft. Der automatisierte Review ergibt `needs revision` mit zehn Befunden, davon fünf mit hoher Relevanz. Die Datei darf deshalb nicht als vollständig erfolgreicher (`SUCCESS`) monatlicher Lauf gelten.

Die strukturellen Prüfungen bestanden:

- `openpyxl`-Reopen: bestanden
- XLSX-ZIP-Prüfung (`testzip()`): bestanden, Ergebnis `None`
- Formel-Fehlertoken: keine gefunden
- LibreOffice-Konvertierung: technisch bestanden; der visuelle Render-Review zeigt jedoch konkrete Layoutmängel

Die geprüfte Originaldatei wurde nicht verändert. Die visuelle Prüfung erfolgte an einer Kopie unter `Preisvergleich_Pflichtenheft_Review_20261013\workbook_copy.xlsx`.

## Befunde

| ID | Schwere | Befund | Nachweis | Konsequenz |
|---|---|---|---|---|
| F1 | Hoch | Datenstand veraltet | zentrale Ansicht 01.09.2026; OpenRouter-Free 27.08.2026; Reviewdatum 13.10.2026 | Kein aktueller monatlicher Stand |
| F2 | Mittel | Zentraler Vergleich enthält OpenAI direkt | `Vergleich Marktplätze!L2:P2` | Zielquelle OpenCode Zen/Go plus OpenRouter ist nicht sauber abgegrenzt |
| F3 | Hoch | Keine expliziten Provider-Modell-IDs im zentralen Vergleich | nur `Match / source`, keine zentrale `model_id`/`permaslug`-Spalte | Exakte, reproduzierbare Joins sind nicht prüfbar |
| F4 | Hoch | Benchmark- und Transportquelle nicht getrennt | keine `benchmark_source`-/`transport_source`-Felder | AA-Primärdaten und OpenRouter-Transport können nicht sauber auditiert werden |
| F5 | Mittel | Retrieval-/`as_of`-Metadaten nicht als strukturierte Felder | Datumsangaben stehen überwiegend in Freitexten | Quellenfrische und Fallback-Status sind nicht maschinenlesbar |
| F6 | Hoch | Lokaler LM-Studio-Bestand fehlt | Blatt `whichllm - local Bench` enthält Hardware und `Recommended Models`, aber keine installierte LM-Studio-Inventarliste | Das Zielbild lokaler Hauptmodelle ist nicht erfüllt |
| F7 | Hoch | Keine aktiven MATH-500-/AIME-/GPQA-Spalten im zentralen Vergleich | Hauptheader enthält `Legacy Math / Knowledge`; die Math-Daten stehen in einer historischen Zusatzsektion | Mathematikpriorität und exakte Benchmarkzuordnung sind nicht in der aktiven Modellzeile abgebildet |
| F8 | Mittel | Knowledge bleibt im aktiven Header | `Vergleich Marktplätze!T3 = Legacy Math / Knowledge` | Knowledge ist laut Pflichtenheft out of scope und darf keine aktive Score-Dimension sein |
| F9 | Mittel | Empirische Kostenformel ist nicht hergeleitet | zahlreiche Formeln verwenden `...+10*Cached Read...`; keine OpenRouter-Log-Stichprobe, Herleitung, Einheit oder Aktualisierungsregel im Workbook | Die Formel kann sachlich plausibel sein, ist aber nicht reproduzierbar dokumentiert |
| F10 | Mittel | AA-Snapshot-/Hash-Provenienz fehlt | kein sichtbarer API-Endpunkt `/api/v2/language/models`, kein Content-Hash | Snapshot-Fallback und Datenintegrität sind nicht prüfbar |

## Benchmark- und Identitätsbewertung

Positiv ist, dass die aktive Ansicht bereits die drei AA-nahen Kompositspalten `AI Index`, `Coding Index` und `Agentic Index` enthält und in Freitexten exakte Varianten beziehungsweise `unverified` erwähnt werden.

Das genügt aber noch nicht für das Pflichtenheft, weil die maschinenlesbare Herkunft fehlt. Besonders problematisch sind:

- freie Match-Texte statt eindeutiger Provider-ID und kanonischer Identität;
- keine getrennte Kennzeichnung, ob ein Wert direkt von AA oder über OpenRouter transportiert wurde;
- kein API-Stand, keine Indexversion, kein `as_of` und kein Snapshot-Hash je Evidenzquelle;
- MATH/AIME/GPQA nicht als aktive, getrennte Benchmarkfelder;
- historische Math-Kompositwerte mit GSM8K und familienbezogenen Zuordnungen, obwohl die neue Regel eine exakte Variante verlangt;
- `Legacy Math / Knowledge` im aktiven Header trotz ausdrücklichem Out-of-Scope-Status.

## Kostenformel: Präzisierung nach Nutzerhinweis

Die im Workbook verwendete Cache-Komponente wird nach Nutzerangabe empirisch aus OpenRouter-Logs abgeleitet. Das ist mit dem Pflichtenheft vereinbar, sofern mindestens Folgendes dokumentiert wird:

- Zeitraum und Datenstand des verwendeten OpenRouter-Logs;
- Anzahl und Auswahl der Stichproben beziehungsweise Aufgaben;
- Tokenprofil und Cache-Read-/Cache-Write-Annahmen;
- Herleitung des Koeffizienten, aktuell insbesondere der `10×`-Faktor;
- Einheit der resultierenden Kosten;
- Umgang mit Ausreißern, fehlenden Logs und unterschiedlichen Modellvarianten;
- Regel, wann der Koeffizient neu berechnet wird;
- Ausschluss nicht vergleichbarer Modelle aus der Pareto-Auswertung.

Der Befund F9 ist daher ein Dokumentations- und Reproduzierbarkeitsmangel, kein Nachweis eines falschen Zahlenwerts.

## Visuelle Prüfung

LibreOffice 26.8.0.3 erzeugte aus der Kopie eine 38-seitige PDF-Datei:

`Doku-intern\Preisvergleich_Pflichtenheft_Review_20261013\workbook_copy.pdf`

Die visuelle Prüfung der gerenderten Seiten zeigte:

- auf der Benchmarks-Seite überlagerte beziehungsweise abgeschnittene Hyperlink-/Quelltexte;
- auf mehreren OpenCode-Zen-Seiten abgeschnittene Randtexte und unglückliche Seitenumbrüche;
- eine getrennte Kosten-/Median-Darstellung, bei der Beschriftungen und Tabelleninhalt über mehrere Seiten auseinanderfallen;
- eine insgesamt sehr breite beziehungsweise nicht druckoptimierte Darstellung der Quellen- und Notizbereiche.

Damit ist die technische PDF-Erzeugung erfolgreich, die visuelle Konformität aber noch nicht erfüllt. Vor einem `SUCCESS`-Status muss die Druckfläche beziehungsweise die Darstellung der relevanten Blätter verbessert oder die visuelle Einschränkung ausdrücklich als `qa_pending` dokumentiert werden.

## Skill-Nachbesserungen

Der neue Skill wurde unter [monthly-price-benchmark-workbook]($HOME\.agents\skills\monthly-price-benchmark-workbook\SKILL.md) angelegt. Er enthält:

- getrennte Modi für Review, Refresh und Validate;
- die AA-/OpenRouter-/Hugging-Face-/LM-Studio-Quellenhierarchie;
- exakte Identitäts- und Provenienzregeln;
- die differenzierten Gesamt-, Bereichs- und Zeilen-Gates;
- die Regel, dass empirische OpenRouter-Log-Koeffizienten erlaubt, aber dokumentationspflichtig sind;
- einen read-only Review-Helper unter `scripts\review_workbook.py`;
- die kompakte Referenzrichtlinie unter `references\policy.md`.

Der Helper wurde gegen die geprüfte Ergebnisdatei ausgeführt und reproduzierte den Befund `needs revision` mit den Codes:

`freshness`, `scope-openai-block`, `identity-columns`, `benchmark-provenance`, `retrieval-metadata`, `local-lmstudio`, `math-fields`, `knowledge-scope`, `cost-magic-number`, `aa-snapshot`.

## Validierung des Skills

- Skill-Strukturvalidator: bestanden (`Skill is valid!`)
- Ruff für `scripts\review_workbook.py`: bestanden
- Python-Kompilierung: bestanden
- Review-Helper gegen die Ergebnisdatei: ausgeführt, Befunde reproduziert
- Originalarbeitsmappe: unverändert

## Erforderliche nächste Änderungen am Workbook

Für einen konformen Refresh müssen mindestens folgende Punkte umgesetzt werden:

1. aktuelle AA- und OpenRouter-Daten mit Abrufzeit, `as_of`, Version, Endpoint und Hash einlesen;
2. zentrale Provider-IDs und kanonische Modellidentitäten ergänzen;
3. `benchmark_source`, `transport_source`, Status und Fallback-Level strukturiert ausweisen;
4. den LM-Studio-Hauptmodellbestand aus der tatsächlichen Inventur integrieren;
5. aktive MATH-500-, AIME- und optionale GPQA-Diamond-Felder ergänzen; Knowledge aus dem aktiven Ranking entfernen;
6. die OpenRouter-Log-Herleitung der Kostenformel dokumentieren;
7. OpenAI direkt und sonstige historische Marketplace-Informationen aus dem aktiven Kernvergleich trennen;
8. Druckbereiche, Spaltenbreiten, Zeilenumbrüche und Quellenblätter für die LibreOffice-Renderprüfung überarbeiten;
9. anschließend erneut Backup, Reopen, Formeln, ZIP, Render und den Skill-Review ausführen.

Bis diese Schritte mit aktuellen Quelldaten durchlaufen wurden, ist der korrekte Zustand `needs revision`, nicht `SUCCESS`.
