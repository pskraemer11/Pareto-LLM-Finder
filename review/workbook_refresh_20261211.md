# Workbook-Refresh vom 11.12.2026 – Review-Bericht

Stand der Arbeitsmappe: 2026-12-11; Bericht erstellt: 14.12.2026

## Ergebnis

Beobachtung: Die Arbeitsmappe `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261211_v2.xlsx` ist strukturell intakt. ZIP-Test und erneutes Öffnen mit openpyxl waren erfolgreich, es wurden keine gespeicherten Formel-Fehler gefunden, und das einzige XY-Diagramm ist mit Datenreihen und gefüllten Diagramm-Caches vorhanden. Der LibreOffice-PDF-Render zeigt die Diagrammpunkte und die drei Pareto-Beschriftungen; der breite Diagrammbereich wird im Standard-PDF-Export jedoch durch Seitenumbrüche auf die Seiten 30 und 34 geteilt.

Schlussfolgerung: Aus den ausgeführten Prüfungen ergibt sich kein Hinweis auf eine beschädigte Arbeitsmappe oder ein fehlendes Diagramm. Die Aussage betrifft Struktur, gespeicherte Formel- und Diagramm-Caches sowie den sichtbaren Render; eine Neuberechnung aller Formeln in einer Calc-Kopie und eine inhaltliche Nachprüfung der externen Quellen wurden nicht ausgeführt (siehe Grenzen).

## Befund

### Ausgangslage

Der übergebene Ist-Zustand lautet: Die geprüfte Datei wurde am 11.12.2026 gegen 09:39 UTC direkt über `automation/refresh_workbook.py` erzeugt, nicht über `automation/start_monthly_run.ps1`. Quelle war die Fassung vom 10.12.2026 mit einem bytegleichen Backup daneben. Der Nutzer hat die Arbeitsmappe am 13.12.2026 in LibreOffice geöffnet und gespeichert. Beobachtung aus dieser Prüfung: Die Arbeitskopie ist 692.524 Byte groß; die übergebene Vergleichsgröße der Fassung im letzten Commit beträgt 678.138 Byte. Die Differenz steht im übergebenen Ist-Zustand als erwartbare Folge der LibreOffice-Speicherung durch den Nutzer.

### Blätter, Formeln und gespeicherte Fehler

Beobachtung: openpyxl las sieben Blätter in dieser Reihenfolge: `whichllm - local Bench`, `Benchmarks`, `Vergleich Marktplätze`, `AA Intelligence vs OR Kosten`, `Kostenprofil OpenRouter`, `Datenquellen`, `LM Studio Status`. Ein Blatt `OpenRouter Modelle` ist nicht vorhanden. Die gespeicherten Umfänge und die Anzahlen nicht leerer Zellen lauten: `whichllm - local Bench` 1.026 Zeilen und 257 Spalten (`A1:IW1026`, 101 nicht leere Zellen); `Benchmarks` 43 Zeilen und 257 Spalten (`A1:IW43`, 97 nicht leere Zellen); `Vergleich Marktplätze` 330 Zeilen und 23 Spalten (`A1:W330`, 5.461 nicht leere Zellen); `AA Intelligence vs OR Kosten` 107 Zeilen und 27 Spalten (`A1:AA107`, 1.874 nicht leere Zellen); `Kostenprofil OpenRouter` 13 Zeilen und 10 Spalten (`A1:J13`, 45 nicht leere Zellen); `Datenquellen` 9 Zeilen und 8 Spalten (`A1:H9`, 41 nicht leere Zellen); `LM Studio Status` 9 Zeilen und 5 Spalten (`A1:E9`, 28 nicht leere Zellen).

Beobachtung: In der Lesart `data_only=False` enthält die Arbeitsmappe 1.758 Formeln: 318 auf `Vergleich Marktplätze`, 1.438 auf `AA Intelligence vs OR Kosten` und 2 auf `Kostenprofil OpenRouter`; die übrigen Blätter enthalten keine Formeln. In beiden Lesarten (`data_only=False` und `data_only=True`) wurden null Treffer für `#REF!`, `#VALUE!`, `#NAME?`, `#DIV/0!` und `#N/A` gefunden; die Zahl der Zellen mit Fehlertyp (`data_type = e`) beträgt in beiden Lesarten ebenfalls null.

Beobachtung: 302 Formelzellen haben in der Lesart `data_only=True` keinen numerischen oder textuellen Cache-Wert (`None`). Davon entfallen 146 auf Spalte I von `Vergleich Marktplätze` und je 52 auf die Spalten N, O und U von `AA Intelligence vs OR Kosten`. Der Formeltext dieser Zellen enthält jeweils einen `""`-Zweig, etwa `=IF(COUNTA(E5:H5)>0, ..., "")` in `Vergleich Marktplätze!I5`. Schlussfolgerung: Diese 302 Zellen sind keine fehlenden Formeln, sondern gespeicherte Leer-Ergebnisse der Formeln; die Formeln selbst sind in der Lesart `data_only=False` vorhanden.

### Diagramm und Diagramm-Caches

Beobachtung: Die XLSX-Datei enthält genau einen Diagrammteil, `xl/charts/chart1.xml`, und ein Blatt mit einem Diagramm: `AA Intelligence vs OR Kosten` mit einem `ScatterChart` aus 6 Datenreihen. Die Chart-Titeltexte im XML lauten `AA Intelligence Index vs. OpenRouter-Task-Kosten`, `OpenRouter-Task-Kosten × 1000 (USD)` und `Artificial Analysis Intelligence Index`. Die Datenreihen verwenden folgende Bereiche: Hauptserie `N6:N100` und `O6:O100`; Serie `Pareto-Grenze` mit `Y6:Y8` und `Z6:Z8`; je eine Ein-Punkt-Serie für `Muse Ember 1.1 (Max) (free)` mit `Y6` und `Z6`, für `GPT-6.1 Terra (Max)` mit `Y7` und `Z7` und für `GPT-6.2 Sol (Max)` mit `Y8` und `Z8`; Serie `_axis_bounds` mit `P101:P102` und `Q101:Q102`.

Beobachtung: Jede der 6 Datenreihen besitzt numerische Diagramm-Caches (`numCache`) mit gespeicherten `pt`-Werten und einen Titel-Cache (`strCache`). Die deklarierten Punktzahlen (`ptCount`) und die tatsächlich gespeicherten Cache-Punkte lauten: Hauptserie 95 deklariert und je 43 Cache-Punkte in X und Y; Pareto-Grenze 3 und 3; jede der drei Ein-Punkt-Serien 1 und 1; `_axis_bounds` 2 und 2. Auf dem Blatt stimmen die 43 Cache-Punkte mit den 43 numerischen Zellenpaaren in `N6:N100` und `O6:O100` überein. Die übrigen 52 Zeilen dieser Hilfsbereiche sind leer.

Schlussfolgerung: Die Diagramm-Caches enthalten Werte. Dass die Hauptserie nur 43 statt 95 Punkte im Cache hat, folgt aus dem geprüften Formeltext und den Achsenwerten: `N` und `O` übernehmen die Basiswerte aus `S` und `T` nur innerhalb der Achsensteuerung (`C4` = 0, `E4` = 10, `G4` = 0, `I4` = 70); alle 52 leeren Zeilen liegen mit ihrem X-Basiswert oberhalb von 10, während die Y-Basiswerte der 95 Zeilen zwischen 4 und 57 liegen. Die Achsenbegrenzungsserie speichert die Punkte (0, 0) und (30,6907860584508, 70); die zweite X-Koordinate stammt aus `=MAX($E$4,MAX($V$6:$V$8))`.

### Kernzahlen auf `Vergleich Marktplätze`

Beobachtung: Die Kopfzeile steht in Zeile 4. Die Modellzeilen sind die Zeilen 5 bis 322, also 318 Zeilen; die Zeilen 323 und 324 sind leer, und die Zeilen 325 bis 330 enthalten sechs erklärende Fußnoten in Spalte A. In diesen 318 Modellzeilen wurden folgende Zählwerte gefunden: 186 Zeilen mit numerischem AA-Intelligence-Wert in Spalte D; 229 Zeilen mit numerischem Input-Preis in Spalte E und 229 mit numerischem Output-Preis in Spalte F; 172 Zeilen mit numerischem Cached-Read-Preis in Spalte G; 45 Zeilen mit numerischem Cached-Write-Preis in Spalte H; 172 Zeilen mit numerischem Task-Kosten-Cache in Spalte I (`data_only=True`); 95 Zeilen, in denen sowohl Spalte D als auch Spalte I numerisch sind. Spalte I enthält in allen 318 Modellzeilen eine Formel; 172 dieser Formeln haben einen numerischen Cache-Wert und 146 ein Leer-Ergebnis.

Beobachtung: Spalte J (`Pareto`) enthält genau dreimal den Wert `JA`, sonst ist sie in den Modellzeilen leer. Die drei Pareto-Zeilen sind: Zeile 62, `Muse Ember 1.1 (Max) (free)`, Intelligence 41, Task-Kosten 0; Zeile 37, `GPT-6.1 Terra (Max)`, Intelligence 51, Task-Kosten 0,0153453930292254 USD; Zeile 17, `GPT-6.2 Sol (Max)`, Intelligence 57, Task-Kosten 0,0306907860584508 USD. Die Statuswerte in Spalte V der 318 Modellzeilen lauten: 95-mal `AA benchmark + OpenRouter price`, 89-mal `AA benchmark only`, 77-mal `OpenRouter price only`, 55-mal `OpenRouter price only; Taskkosten unverified: Cache-Read-Preis fehlt`, 2-mal sinngemäß dieselbe unverified-Form mit AA- und OpenRouter-Anteil.

Schlussfolgerung: Die 146 Leer-Ergebnisse in Spalte I setzen sich aus den Gruppen ohne verwertbaren Task-Kosten-Wert zusammen (89 + 55 + 2 = 146); das ist mit dem Formeltext vereinbar, der ohne Preise oder ohne numerischen Cached-Read-Preis bei vorhandenem Cacheprofil den Zweig `""` liefert. Eine eigene Pareto-Neuberechnung aus den Rohpreisen wurde nicht ausgeführt; geprüft wurden die gespeicherten Kennzeichnungen und die mit ihnen übereinstimmenden Diagramm-Hilfswerte, nicht die fachliche Pareto-Ableitung.

### Kostenprofil OpenRouter

Beobachtung: Das Blatt nennt als Logquelle `explorer_total_costs_2026-06-30_2026-12-10.csv`, als Zeitraum 2026-07-01 bis 2026-12-01 und als Preisformel die gewichtete Formel aus uncached Input, Cache und Output je Aufgabe. Die Profilzeilen enthalten 445 Aufgaben ohne Cache und 36.954 mit Cache; die Summe 37.399 stimmt mit dem gespeicherten Wert in `B10` überein. Die Aufgabenanteile in `C8` und `C9` summieren sich auf 1 (rechnerisch 0,9999999999999998) und die Kostenanteile in `D8` und `D9` auf 1 (rechnerisch 1,0000000000000002); die Formeln in `C10` und `D10` lauten `=C8+C9` und `=D8+D9` mit Cache-Wert 1. Die nachgerechnete gewichtete Größe `(H8 × B8 + H9 × B9) / B10` ergibt 0,002555526618358778 und stimmt mit dem gespeicherten Wert in `H10` überein.

Beobachtung: `I10` enthält 116,154197 und stimmt damit mit der im Blatt dokumentierten Log-Summe (`cost_total` 116,154197 USD, Nutzerangabe 116,00 USD, Differenz 0,154197 USD) und mit dem Eintrag auf `Datenquellen` überein. Die beiden Einzelwerte `I8` (0,14262) und `I9` (95,43152) summieren sich dagegen auf 95,57414; `I10` liegt um 20,580057 USD über dieser Summe, und die Spalte J (`Cache-Adjustment gesamt`) enthält in den Zeilen 8 bis 10 keine Cache-Werte. Einordnung: `I10` ist aus den beiden I-Einzelzellen allein nicht als deren Summe ableitbar; das Blatt dokumentiert `I10` jedoch ausdrücklich als Log-Gesamtsumme. Daraus wurde ohne zusätzliche Fachlogik keine Fehlerbehauptung abgeleitet.

### Datenquellen und lokaler Bereich

Beobachtung: Auf `Datenquellen` stehen für Artificial Analysis 792 Datensätze aus 4 Seiten, Indexversion 5, Abruf am 2026-12-11; für den OpenRouter-Katalog 180 Modelle mit dem Hinweis auf 180 Short-Context-Modelle mit numerischen Preisen; für das Kostenprofil die CSV mit 70 Zeilen und `cost_total` 116,154197 USD gegenüber der Nutzerangabe 116,00 USD. Für LM Studio steht dort `not updated` mit der Begründung, dass Inventurpfade und lokale API im Lauf nicht verfügbar waren. Das Blatt `LM Studio Status` zeigt dieselben drei Prüfpunkte als `not updated` und hält den vorherigen lokalen Bestand für unverändert.

### Visueller Render

Beobachtung: Die Arbeitsmappe wurde mit LibreOffice headless (`soffice.com`, dynamisch aus dem Programmverzeichnis aufgelöst, isoliertes `UserInstallation`-Profil, geerbtes `PYTHONHOME`/`PYTHONPATH` nur für den Kindprozess entfernt) nach PDF konvertiert. `pdfinfo` meldet 46 Seiten, A4 (595,304 × 841,89 pts), 854.615 Byte, Creator `Calc`, PDF 1.7, nicht verschlüsselt. Die PNG-Render zeigen: Auf den Seiten 14 und 15 beginnt das Blatt `AA Intelligence vs OR Kosten` mit der Tabelle (Spalten A bis C); dort ist noch kein Diagramm sichtbar, und Titel- sowie Achsensteuerungszeilen werden am Seitenrand abgeschnitten. Auf Seite 30 ist das linke Fragment des XY-Diagramms sichtbar: Titelrest `AA Intelligence`, senkrechte Y-Achsenbeschriftung `Artificial Analysis Intelligence Index` mit Skalenwerten von 0,0 bis 80,0, X-Skala mit `$0,00`, `$5,00` und `$10,00`, zahlreiche blaue Punkte vorwiegend bei kleinen X-Werten, eine gepunktete Pareto-Linie und die Beschriftung `Muse Ember 1.1 (Max) (free)` an der linken oberen Punktgruppe. Auf Seite 34 ist das rechte Fragment sichtbar: Titelrest `Index vs. OpenRouter-Task-Kosten`, X-Skala von `$15,00` bis `$35,00`, Achsenbeschriftung `OpenRouter-Task-Kosten × 1000 (USD)`, die weiterlaufende gepunktete Linie sowie die beschrifteten Punkte `GPT-6.1 Terra (Max)` und `GPT-6.2 Sol (Max)`. Die Seiten 31 bis 33 zeigen Tabellenfortsetzungen ohne Diagramm.

Schlussfolgerung: Calc rendert das Diagramm mit Punkten, Pareto-Linie, Achsen und den drei Modellbeschriftungen. Im Standard-Export der gesamten Arbeitsmappe liegt jedoch keine einzelne Seite vor, die das ganze Diagramm enthält; es ist durch die A4-Seitenaufteilung in zwei Fragmente geschnitten. Das ist ein Befund zur Druckpaginierung dieses Exports und kein durch die XML- und Cache-Prüfung gestützter Hinweis auf ein fehlendes oder leeres Diagramm.

## Prüfungen

| Prüfung                                       | Ergebnis                                                                                                                                                      |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SHA-256 der Arbeitsmappe vor der Prüfung      | `5314F02E17E5A18E3BC1C71EFBFF13175BD620C320A8FF861872C31021BDFD14`, 692.524 Byte                                                                              |
| SHA-256 der Arbeitsmappe nach allen Prüfungen | `5314F02E17E5A18E3BC1C71EFBFF13175BD620C320A8FF861872C31021BDFD14`, byte-unverändert                                                                          |
| ZIP-Integrität                                | `python -m zipfile -t` meldet `Done testing` mit Exitcode 0; openpyxl-ZIP-Test `testzip()` liefert `None`; 33 Einträge                                        |
| Blätter und Umfänge                           | 7 Blätter wie im übergebenen Ist-Zustand; kein Blatt `OpenRouter Modelle`; Umfänge und nicht leere Zellen siehe Befund                                        |
| Formeln (`data_only=False`)                   | 1.758 Formeln gesamt; davon 318 auf `Vergleich Marktplätze`, 1.438 auf `AA Intelligence vs OR Kosten`, 2 auf `Kostenprofil OpenRouter`                        |
| Gespeicherte Fehler (`data_only=False`)       | 0 Treffer für `#REF!`, `#VALUE!`, `#NAME?`, `#DIV/0!`, `#N/A`; 0 Zellen mit Fehlertyp                                                                         |
| Gespeicherte Fehler (`data_only=True`)        | 0 Treffer für dieselben fünf Fehler-Tokens; 0 Zellen mit Fehlertyp                                                                                            |
| Formel-Caches der Zellen                      | 302 Formeln mit Leer-Ergebnis `""`, gelesen als `None`; 146 in `Vergleich Marktplätze!I`, je 52 in `AA Intelligence vs OR Kosten!N`, `O` und `U`              |
| Diagrammbestand                               | 1 `ScatterChart` auf `AA Intelligence vs OR Kosten` mit 6 Datenreihen in `xl/charts/chart1.xml`                                                               |
| Diagramm-Caches                               | Alle 6 Reihen mit `numCache`-Punkten; Hauptserie 43 gespeicherte Punkte je Achse bei `ptCount` 95; Pareto-Grenze 3; drei Einzelpunkte je 1; `_axis_bounds` 2  |
| Kernzahlen Vergleich                          | 318 Modellzeilen; 186 mit Intelligence, 229 mit Preisen, 172 mit numerischem Task-Kosten-Cache, 95 mit Intelligence und Task-Kosten, 3 Pareto-Zeilen mit `JA` |
| Kostenprofil                                  | 445 + 36.954 = 37.399 Aufgaben wie gespeichert; Anteile summieren sich auf 1; gewichteter Wert `H10` nachgerechnet; `I10` = 116,154197 wie dokumentiert       |
| Datenquellen-Blatt                            | AA 792 Datensätze, Indexversion 5; OpenRouter 180 Modelle; Kosten-CSV 70 Zeilen; LM Studio `not updated`                                                      |
| LibreOffice-PDF                               | 46 Seiten, A4, 854.615 Byte, Creator `Calc`, PDF 1.7, nicht verschlüsselt                                                                                     |
| PNG-Render Diagramm                           | Seiten 30 und 34 zeigen Punkte, Achsen, Pareto-Linie und Beschriftungen als zwei Fragmente; keine vollständige Diagrammseite im Export                        |

## Dateien

- Geprüfte Arbeitsmappe: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261211_v2.xlsx`
- Dieser Bericht: `review/workbook_refresh_20261211.md`
- PDF-Render: `review/render_20261211/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261211_v2.pdf`
- PNG-Render der Seiten 14, 15, 31, 32 und 33: `review/render_20261211/seite-14.png`, `seite-15.png`, `seite-31.png`, `seite-32.png`, `seite-33.png`
- PNG-Render der Diagrammfragmente: `review/render_20261211/diagramm_seite-30.png` und `review/render_20261211/diagramm_seite-34.png`

## Grenzen

- Nicht geprüft: eine Neuberechnung der Formeln in einer LibreOffice-Kopie mit `calculateAll()` und anschließendem erneuten Öffnen. Geprüft wurden die gespeicherten Formeln und ihre gespeicherten Ergebnis-Caches. Die LibreOffice-Speicherung vom 13.12.2026 stammt vom Nutzer und liegt dieser Prüfung als Arbeitskopie vor; sie erklärt die Größendifferenz zur Commit-Fassung.
- Nicht geprüft: die externen Quellen selbst. Artificial Analysis und OpenRouter wurden nicht erneut abgerufen; die auf `Datenquellen` gespeicherten Snapshot-Hashes und Datensatzzahlen wurden als Blattinhalte gelesen, nicht gegen Snapshot-Dateien oder APIs nachgerechnet.
- Nicht geprüft: die fachliche Pareto-Ableitung und die Identitätszuordnung Modell für Modell aus Rohdaten. Geprüft wurden die gespeicherten Pareto-Kennzeichnungen, Statuswerte, Zählwerte und Diagramm-Hilfswerte auf innere Übereinstimmung.
- Nicht geprüft: ein Zellvergleich gegen die Vorgängerfassung vom 10.12.2026 und die bytegleiche Übereinstimmung des Backups; beides ist übergebener Ist-Zustand und wurde nicht neu ermittelt. Ebenfalls nicht geprüft wurden Laufstatus-Dateien, weil der Lauf laut übergebenem Ist-Zustand direkt über `automation/refresh_workbook.py` und nicht über den Monatslauf mit Statusdatei ausgeführt wurde.
- Eingeschränkt geprüft: der visuelle Render. Gerendert und angesehen wurden die PDF-Seiten 14, 15 und 30 bis 34; die übrigen Seiten des 46-seitigen Gesamtexports wurden nicht Bild für Bild angesehen. Im Standard-Export ist das Diagramm auf zwei Seitenfragmente geteilt, sodass keine einseitige Gesamtansicht des Diagramms geprüft werden konnte.
- Nicht inhaltlich geprüft: die historischen Inhalte der Blätter `whichllm - local Bench` und `Benchmarks` über Blattumfang, Zellzahlen, Formel- und Fehlerzählung hinaus sowie der lokale LM-Studio-Bestand, der im Workbook ausdrücklich als `not updated` geführt wird.
