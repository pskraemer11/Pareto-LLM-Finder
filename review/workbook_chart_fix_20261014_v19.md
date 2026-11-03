# Reparatur des AA-Intelligence-/OpenRouter-Kosten-Diagramms

Datum: 2026-10-14  
Arbeitskopie: `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v19.xlsx`  
Ausgangsdatei: `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v18.xlsx`  
Backup: `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v18.before_chart_fix_20261014.xlsx`

## Befund

V18 enthielt ein natives XY-Diagramm mit den richtigen Bereichsbezügen, aber
keine `numCache`-Werte in `xl/charts/chart1.xml`. Die Hilfszellen für die
Diagrammwerte waren überwiegend Formeln ohne gespeicherte Ergebnisse. Dadurch
importierte LibreOffice nur den Diagrammrahmen mit Achsen und Gitter.

## Reparatur

Die vorhandenen Formelreferenzen wurden beibehalten. Nach dem Speichern werden
jetzt initiale OOXML-Caches aus den numerischen Hilfsbereichen geschrieben:

- 239 Punkte der Hauptserie AA Intelligence vs. Task-Kosten;
- 10 Punkte der Pareto-Grenze;
- 12 zusätzliche Ein-Punkt-Serien für die festen Pareto-Modellnamen;
- insgesamt 14 native XY-Serien.

Die Punkte sind weiterhin auf den in `C4:E4` und `G4:I4` gesetzten Bereich
begrenzt. Die Caches sind der sichtbare Startzustand; die Formelbezüge bleiben
für eine spätere Neuberechnung erhalten.

## Prüfungen

- `openpyxl`-Reopen: erfolgreich;
- Diagrammtyp: natives `ScatterChart`/XY-Diagramm;
- Diagrammserien: 14;
- Hauptserienbezüge: `N6:N259` und `O6:O259`;
- Pareto-Serienbezüge: `Y6:Y15` und `Z6:Z15`;
- `numCache`: 28, darunter 239/239 Hauptpunkte und 10/10 Pareto-Punkte;
- Pareto-Serienbezeichnung `Pareto-Grenze`: vorhanden;
- XLSX-ZIP-Prüfung: `testzip() == None`;
- Python-Syntax der Refresh-Automation: erfolgreich.

Die LibreOffice-Render-/UNO-Prüfung konnte nicht erfolgreich abgeschlossen
werden. Der lokale LibreOffice-26.8-Headless-/UNO-Aufruf beendet sich weiterhin
mit `0xC0000409`, ohne PDF-Ausgabe. Daher ist die visuelle Prüfung für V19
`qa_pending`; dies ist ein separates Installations-/Runtimeproblem und kein
fehlender Diagramm- oder Pareto-Datenbereich in der XLSX-Datei.

Während der Prüfung wurde zusätzlich die Meldung gemeldet, dass
`C:\Program Files\LibreOffice\program\bootstrap.ini` beschädigt sei. Eine
erneute Dateiprüfung fand die Datei mit 112 Bytes und einer plausiblen
`[Bootstrap]`-Konfiguration vor; `soffice.com --version` und
`soffice.exe --version` endeten jeweils mit Exitcode 0. Der konkrete
Bootstrap-Fehler war damit nicht reproduzierbar. Die Datei wurde vorsichtshalber
nicht verändert. Bei erneutem Auftreten zuerst alle LibreOffice-Prozesse
schließen, die Datei sichern und anschließend eine Reparaturinstallation von
LibreOffice 26.8 ausführen.

## Dauerhafte Änderung

`automation\refresh_workbook_20261013.py` erzeugt im Produktionslauf keine
statischen Diagramm-Caches und keine unsichtbaren Grenzserien mehr. Die
Diagramme referenzieren ausschließlich die Formel-Hilfsbereiche `N/O` und
`Y/Z`, und die Arbeitsmappe wird mit automatischer vollständiger
Neuberechnung gespeichert. Dadurch kann Calc die Daten- und Achsenskalierung
nach einer Änderung von `E4`/`I4` aktualisieren.

## Dynamische Variante V20

Die anschließende Arbeitskopie
`workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v20.xlsx`
entfernt die statischen `numCache`-Werte und die beiden unsichtbaren
Grenzserien aus V19. Sie enthält 12 native XY-Serien: Hauptserie,
Pareto-Grenze und die zehn festen Pareto-Beschriftungsserien.

Der Headless-Renderlauf für V20 endet auf der lokalen Installation weiterhin
mit `0xC0000409` ohne PDF-Ausgabe. Die F9-/Calc-Wirkung ist deshalb lokal noch
offen und muss nach dem Öffnen der V20-Datei in der reparierten GUI-Installation
geprüft werden.

## Formel-Cache-Variante V21

V20 war in Calc beim Öffnen leer, weil die Formelzellen des Hilfsbereichs zwar
Formeln, aber keine gespeicherten Ergebniswerte enthielten. V21 basiert auf
V20 und schreibt initiale `<v>`-Ergebnisse direkt in die Formelzellen für
`N/O`, `Y/Z` sowie die Randwerte `P260:Q261`. Die Diagramm-XML selbst enthält
weiterhin keine statischen `numCache`-Werte und keine Grenzserien.

Damit soll Calc beim Öffnen sichtbare Punkte erhalten, während eine Änderung
von `E4` beziehungsweise `I4` und anschließendes `F9` die formelbasierten
Hilfswerte neu berechnen kann. V21 ist die zu testende Arbeitskopie:
`workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v21.xlsx`.
