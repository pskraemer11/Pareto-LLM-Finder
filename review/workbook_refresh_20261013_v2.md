# Nachbesserung Workbook-Refresh 2026-10-13

## Ergebnis

Die zentrale Vergleichstabelle wurde auf eine breitere, getrennte Zusammenführung umgestellt:

- Artificial Analysis liefert die Benchmarks.
- OpenRouter liefert ausschließlich Modellidentität, Short-Context-Auswahl und Preise.
- OpenRouter-Benchmarkwerte und OpenRouter-AA-Transportspalten sind aus dem aktiven Workbook entfernt.
- OpenCode Zen bleibt als separater Preisblock enthalten.
- OpenCode Go sowie weitere Interferenzanbieter bleiben außerhalb des aktiven Vergleichs.

Status: `PARTIAL_SUCCESS`. Der externe LM-Studio-Bereich bleibt wegen fehlender Inventardateien und nicht erreichbarer lokaler API `not updated`; die externen Quellen und die Arbeitsmappe wurden aktualisiert.

## Modellabdeckung

| Kennzahl | Ergebnis |
|---|---:|
| AA-Datensätze geladen | 699 |
| Eindeutige AA-Varianten mit mindestens einem Composite-Index | 689 |
| OpenRouter-Katalogmodelle geladen | 461 |
| OpenRouter Short-Context-Modelle mit Input-/Output-Preis | 356 |
| Eindeutige AA-Varianten mit OpenRouter-Preis-Match | 151 |
| Arbeitszeilen im zentralen Vergleich | 900 |
| AA-Intelligence-Werte in den Arbeitszeilen | 695 |
| AA-Coding-Werte in den Arbeitszeilen | 258 |
| AA-Agentic-Werte in den Arbeitszeilen | 166 |
| OpenRouter-Preiszeilen in den Arbeitszeilen | 459 |
| Berechnete OpenRouter-Kosten je Aufgabe | 459 |

Die höhere Zeilenzahl gegenüber der Zahl eindeutiger Modelle entsteht dort, wo eine AA-Variante auf mehrere OpenRouter-Provider-/Modell-IDs abgebildet wird. So bleiben unterschiedliche Providerpreise sichtbar, ohne Benchmarks oder Preiswerte zwischen Varianten zu vererben.

## Identitätslogik

Die Zuordnung verwendet eine deterministische Identität aus:

1. normalisiertem Modellbasisnamen und Versionsnummer;
2. Annex-/Variantenbestandteilen wie Flash, Pro, Plus, Max, Ultra oder Mini;
3. Reasoning-Effort wie `min`, `low`, `medium`, `high`, `xhigh`, `max`, `reasoning` oder `none`;
4. Provider als Tie-Breaker.

Punkt-, Bindestrich- und Datumsvarianten werden normalisiert. `:free` sowie ausdrücklich als `long`/`extended` gekennzeichnete Varianten werden nicht als eigene Short-Context-Zeile priorisiert. Bei mehreren kurzen Varianten je Identität wird die kürzeste verfügbare Kontextlänge verwendet. Ein fehlender Effort auf einer Seite wird als `effort unspecified on one side` ausgewiesen und nicht als exakte Effort-Gleichheit behauptet.

## Arbeitsmappe und Prüfung

- Kanonische Projektmappe: `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx`
- Neue geprüfte Fassung: `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013_v2.xlsx`
- Ursprünglich gesperrte, nach dem Schließen ersetzte Arbeitskopie: `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013.xlsx`
- Vorheriger Stand als Backup: `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze.backup_20261013.xlsx`
- Renderprüfung: `review\render_20261013_v2\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013_v2.pdf`

Die kanonische Projektmappe und die neue v2-Arbeitskopie sind byte-identisch. SHA-256: `3B924979732F8092BAFF647BE504BF125566ACF7BD1C1CFC11261799A39F9BD3`.

Die Strukturprüfung ergab neun Tabellenblätter, 1.907 Formeln, keine Formel-Fehlertoken und gültige ZIP-Integrität. LibreOffice hat die Formeln neu berechnet; beispielhaft liefern Zen- und OpenRouter-Kosten je Aufgabe numerische Werte. Der PDF-Render umfasst 400 Seiten, weil die zentrale Tabelle mit 900 Zeilen und vielen auditierbaren Spalten druckseitig über mehrere horizontale und vertikale Seiten läuft. Die zentrale Tabellenansicht, OpenRouter-Preisansicht, Datenquellen und Kostenprofil wurden visuell kontrolliert.

Die v1-Arbeitskopie war während der Nachbesserung zunächst gesperrt. Nach dem Schließen wurde sie erfolgreich durch v2 ersetzt. Die drei Projektkopien — kanonische Mappe, v2-Datei und ursprüngliche `_aktualisiert_20261013.xlsx`-Arbeitskopie — sind nun byte-identisch.
