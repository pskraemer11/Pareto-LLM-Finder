# Auswertung: AA Intelligence Index vs. OpenRouter-Task-Kosten

Stand: 2026-10-13

## Umsetzung

- Neues Blatt: `AA Intelligence vs OR Kosten`
- Datenbasis: `Vergleich Marktplätze`
- Benchmarkwert: `AA Intelligence`
- Kostenbasis: berechnete `OpenRouter Kosten / Aufgabe USD`
- sichtbarer x-Wert: `OR Kosten / Aufgabe USD × 1000`
- Datenpunkte: 254 Zeilen mit beiden numerischen Werten
- Diagramm: natives Excel/Calc-XY-Streudiagramm, x = skalierte OpenRouter-Task-Kosten, y = AA Intelligence Index
- Modell- und Provenienzspalten bleiben in der Tabelle erhalten; die neue Tabelle referenziert die zentrale Vergleichstabelle per Formel.

Die angehängte Nutzer-Grafik wurde ausschließlich als visuelle Referenz für die Gegenüberstellung von Intelligence und Kosten verwendet. Ihre Daten, Benchmarks oder Beschriftungen wurden nicht übernommen.

## Prüfung

- XLSX/ZIP-Struktur: bestanden (`ZipFile.testzip() = None` für alle drei Arbeitskopien)
- Diagrammobjekt: bestanden; 1 natives ScatterChart je Arbeitskopie
- Diagrammserien: `N6:N259` als x-Werte und `O6:O259` als y-Werte
- Repräsentative Neuberechnung über LibreOffice/UNO: bestanden; z. B. `G6 = 0,0558685959183675 USD`, `H6 = 55,8685959183675`
- OpenPyXL-Reopen nach Neuberechnung: bestanden; Formelwerte sind wieder als berechnete Werte lesbar
- Ruff für `automation/refresh_workbook_20261013.py`: bestanden
- Native UNO-PNG-Vorschau: technisch ausgeführt, aber die verwendete Mehrfachdokument-Sitzung lieferte in der Vorschau trotz korrekter Blattaktivierung ein anderes bereits geöffnetes Blatt; deshalb gilt die visuelle Prüfung des neuen Diagramms als `qa_pending`, nicht als bestanden.

## Nachbesserung 2026-10-13

Die erste Diagrammserie verwies auf Formelergebniszellen. LibreOffice importierte diese Serie beim Speichern ohne verwertbare `xVal`-/`yVal`-Datenreferenzen; dadurch war das Diagramm leer. Die Reparatur verwendet nun numerische, aus demselben Kostenprofil deterministisch berechnete Hilfswerte in den Spalten N/O und eine OOXML-Scatter-Serie mit den Referenzen `N6:N259` und `O6:O259`. Die sichtbare Tabelle bleibt formelbasiert.

Die anschließende Diagnose zeigte zusätzlich, dass die Achsenskalierung die Daten bereits einlas: Der x-Bereich reichte bis rund 1.876, passend zum maximalen skalierten Kostenwert. Unsichtbar waren ausschließlich die Marker, weil ihre Füllung zusammen mit der Serienlinie deaktiviert worden war. Die Marker sind nun explizit blau gefüllt und umrandet. Zusätzlich werden numerische `numCache`-Werte für x und y im OOXML hinterlegt, damit LibreOffice die Punkte auch ohne vorherige Neuberechnung rendert.

Reparierte Arbeitskopie: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013_repariert_v3.xlsx`

Für diese neue Arbeitskopie gilt: `scatterChart=true`, `barChart=false`, sichtbare Markerfüllung vorhanden, zwei numerische `numCache`-Bereiche mit je 254 Punkten, ZIP-Prüfung bestanden, und das Dateiattribut ist `Archive`/nicht schreibgeschützt.

Die zuvor über UNO geöffneten Original-/Zwischenkopien besitzen weiterhin stale `.~lock`-Marker aus der Hintergrundsitzung. Es läuft kein sichtbarer Excel-/LibreOffice-Prozess; die Marker müssen durch Beenden der betreffenden LibreOffice-/Codex-Sitzung freigegeben werden, bevor die alten Pfade wieder überschrieben werden können.

Die automatische Vollberechnung beim Öffnen ist für die Arbeitsmappe aktiviert. Die Erstellung des Blatts ist außerdem im Refresh-Skript verankert und wird bei zukünftigen Aktualisierungen reproduzierbar erneuert.

## Dateien

- Kanonische Arbeitskopie: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx`
- Aktualisierte Kopie: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013.xlsx`
- V2-Arbeitskopie: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013_v2.xlsx`
- Reparierte V3-Arbeitskopie: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013_repariert_v3.xlsx`
- Vorher-Backups: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze.before_chart_20261013.xlsx` und `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013_v2.before_chart.xlsx`

## Nachbesserung 2026-10-14: Achsensteuerung und Punktidentität

Die finale Arbeitskopie `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v12.xlsx` ergänzt das Blatt `AA Intelligence vs OR Kosten` um vier gelb markierte Eingabezellen:

- `C4` / `E4`: X-minimum / X-maximum
- `G4` / `I4`: Y-minimum / Y-maximum

Die Werte werden über zwei unsichtbare Randserien (`P260:Q261`) an die automatische Diagrammskalierung gekoppelt. Die Tabelle ist nach den skalierten OpenRouter-Task-Kosten in `S` aufsteigend sortiert. Die eigentlichen Chart-Helfer `N:O` filtern Punkte außerhalb des eingegebenen Rechtecks mit `NA()`, sodass die automatische Skalierung nicht mehr durch außerhalb liegende Modelle erweitert wird. Die unveränderten numerischen Basiswerte liegen verborgen in `S:T`.

Für die Interaktion ist jeder Modellpunkt eine eigene XY-Serie. Der Serienname referenziert den Modellnamen in Spalte `R` und wird zusätzlich als `strCache` im Chart-XML hinterlegt. Damit bleibt die Grafik ohne Beschriftungswolke lesbar; beim Überfahren bzw. Auswählen eines Punktes kann Excel/Calc den Modellnamen als Serienname anzeigen. Das XLSX-Format bietet hierfür keinen vollständig portablen, frei definierbaren Klick-Tooltip; deshalb ist Spalte `R` die auditierbare Fallback-Labelquelle.

Finale Struktur-QA für V12: ZIP-Test bestanden; `ScatterChart=1`, `BarChart=0`, 256 XY-Serien (254 Modelle + 2 Randserien), 256 x-/y-Referenzen, 512 numerische Caches, 254 Modellnamen-Caches, keine bekannten Excel-Fehlerwerte im Standardbereich 0–500 / 0–70; die Datei ist `Archive` und nicht schreibgeschützt. Eine deterministische Bereichsprobe mit `E4=500` behält 253 Modellpunkte innerhalb des Bereichs, schließt einen Ausreißer aus und setzt den maximalen Plot-X-Wert auf 500. Die XML-Legende wird nicht künstlich erweitert, weil Calc dies bei vielen Einzelserien instabil interpretieren kann.

## Nachbesserung 2026-10-14: Diagramm reagierte nicht auf E4

Die Prüfung der V12-Arbeitskopie zeigte, dass das Diagramm nach einer LibreOffice-Speicheroperation keine gültigen Zellbezüge mehr enthielt: Die `xVal`-/`yVal`-Formeln waren zu einfachen Nummern (`1`, `3`, …) geworden; die Modellnamen enthielten außerdem die Platzhalter `{sheet_name}` und `{row}`. Deshalb konnte F9 zwar die Hilfsformeln in `N:O` neu berechnen, das Diagramm las diese Zellen jedoch nicht mehr.

Die Refresh-Routine wurde korrigiert. Punktserien referenzieren jetzt echte absolute Bezüge wie `'AA Intelligence vs OR Kosten'!$N$6` und Modellnamen wie `'AA Intelligence vs OR Kosten'!$R$6`. Die vorhandenen Achseneingaben werden beim Neuaufbau des Blatts übernommen, statt ungefragt auf den Standardwert zurückgesetzt zu werden.

Die neue Arbeitskopie `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v13.xlsx` enthält E4=150 aus der bisherigen Arbeitskopie. Struktur-QA: 254 Modellserien plus 2 Randserien, 512 gültige X/Y-Zellbezüge, 254 gültige Modellnamenbezüge, keine Platzhalter oder rein numerischen Diagrammformeln, ZIP-Test bestanden. Eine erneute LibreOffice-Visualprüfung wurde wegen der zuvor dokumentierten `soffice.bin`-Abstürze nicht erzwungen; die Korrektur ist daher strukturell verifiziert, die interaktive F9-Prüfung muss in einer stabilen Calc-Sitzung erfolgen.

## Nachbesserung 2026-10-14: Calc-Kompatibilität und Punktnamen

Der Praxistest mit V13 zeigt, dass die OpenXML-Seriennamen in LibreOffice Calc weder die automatische Achsenaktualisierung zuverlässig steuern noch als Modellnamen im Punkt-Tooltip erscheinen. Calc behandelt diese Informationen als Serienmetadaten; beim Anklicken werden weiterhin Punktnummern und Koordinaten angezeigt.

V16 verwendet deshalb eine zusammenhängende Hauptserie `N6:N259` / `O6:O259` und zwei Randserien `P260:Q261`. Diese Struktur ist für die Neuberechnung nach Änderung von E4 wesentlich robuster als 254 Ein-Punkt-Serien. Der Modellname bleibt in `R` erhalten; `U6:U259` ist als Calc-Datenbeschriftungsbereich vorbereitet.

Die Calc-native Zellbereichs-Datenbeschriftung kann nicht zuverlässig durch OpenPyXL-OOXML erzeugt werden. Dafür gibt es `automation/apply_calc_xy_labels.py`. Das Skript setzt über UNO `DataPointCustomLabelField` auf `U6:U259` und speichert eine separate XLSX-Ausgabe. Die Ausführung war in dieser Sitzung wegen des reproduzierbaren LibreOffice-`soffice.bin`-Absturzes nicht möglich. V16 ist daher für die kompakte dynamische Chartstruktur strukturell geprüft; die sichtbaren Modellnamen auf den Punkten sind bis zur stabilen UNO-Ausführung `qa_pending`.

## Nachbesserung 2026-10-14: Pareto-Grenze als vereinfachte Beschriftungslösung

Die interaktive Modellnamensauswahl per Calc-Mouseover wurde nicht weiterverfolgt: Calc bietet dafür keine verlässliche native Tooltip-Funktion, und ein Makro würde die Arbeitsmappe unnötig abhängig von Makrosicherheit und Benutzeraktionen machen.

Stattdessen berechnet die Refresh-Routine die Pareto-Grenze für Kostenminimierung und Intelligence-Maximierung. Ein Punkt bleibt erhalten, wenn kein anderes Modell zugleich günstiger und intelligenter ist. Die aktuelle Datenbasis ergibt zehn Pareto-Punkte. Die Grafik verwendet nun:

- eine zusammenhängende Hauptserie für alle Modelle und die E4-Filterung,
- eine gepunktete Pareto-Linie,
- zehn zusätzliche Ein-Punkt-Serien mit festem Modellnamen und Datenbeschriftung ausschließlich für die Pareto-Punkte,
- zwei unsichtbare Randserien für C4/E4 und G4/I4.

Die neue Arbeitskopie `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v17.xlsx` enthält die zehn Namen `Nemotron 3 Nano Omni 30B A3B Reasoning`, `Ling 3.0 Flash`, `Solar Mini 4`, `GLM-5.3-Flash`, `Claude Haiku 5.5 (Max)`, `GLM-5.3 (Max)`, `MiMo-V2.6-Pro`, `Muse Spark 1.3 (Max)`, `Claude Sonnet 5.5 (Max, Default Fallback)` und `Claude Opus 5.5 (Max, Default Fallback)` als Pareto-Beschriftungen. Struktur-QA: 14 XY-Serien, 28 X/Y-Referenzen und numerische Caches, zehn Datenbeschriftungslisten, ZIP-Test bestanden, E4=150 erhalten. Die visuelle Calc-Prüfung bleibt wegen der zuvor dokumentierten `soffice.bin`-Abstürze offen.
