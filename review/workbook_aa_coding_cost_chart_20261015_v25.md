# Review: AA Coding Index vs. OpenRouter-Taskkosten – V25

Datum: 15.10.2026  
Arbeitskopie: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v25.xlsx`  
Ausgangsstand: V24; V24 blieb unverändert.

## Änderung

Im letzten Blatt `AA Intelligence vs OR Kosten` wurde unter dem bestehenden Intelligence-Diagramm ein zweites natives XY-Streudiagramm ergänzt: `AA Coding Index vs. OpenRouter-Task-Kosten`. Es verwendet die AA Coding Scores und verifizierten OpenRouter-Taskkosten aus `Vergleich Marktplätze`; Kosten werden wie im vorhandenen Diagramm mit 1000 multipliziert. Fehlende/nicht numerische Werte werden nicht imputiert.

Die Coding-Frontier wird separat berechnet: Taskkosten minimieren und Coding Index maximieren. Alle sieben Frontier-Punkte erhalten feste Modellbeschriftungen; eine E4-Begrenzung ändert nur die sichtbare Teilmenge, nicht die Frontier-Mitgliedschaft. Die Coding-Y-Achse ist unabhängig auf 0–100 gesetzt.

## Dynamische X-Achse und Fehlerkorrektur

Beide Diagramme verwenden dieselbe dynamische Grenzserie mit den X-Endpunkten aus `P214:P215` (C4/E4). Im ersten Coding-Entwurf waren die Argumente für die Coding-Grenzserie vertauscht: OpenPyXL erwartet `Series(y_values, x_values)`. Dadurch wirkte E4 zwar als Filter für die Punktdaten, die automatische X-Skalierung konnte aber fälschlich bis etwa 120 laufen. In V25 referenziert die Coding-Grenzserie korrekt X=`P214:P215` und Y=`AM214:AM215` (0/100).

## QA und Befunde

- 109 verifizierte numerische AA-Coding-/Taskkosten-Paare; separate Coding-Pareto-Frontier: 7 Modelle.
- Ausgangswert E4=5: 32 numerische Coding-Punkte und 3 sichtbare Pareto-Punkte im Fenster.
- Calc/UNO-Prüfkopie: E4 auf 50 gesetzt und gespeichert; Grenzserie wurde `(0, 50)`, 90 Coding-Punkte und 6 Pareto-Punkte blieben sichtbar.
- Direkter LibreOffice-PDF-Export der Prüfkalkulation zeigte beide Diagramme mit Datenpunkten und den Coding-X-Ticks bis 60 bei E4=50. Das ist die übliche automatische Tick-Rundung oberhalb des exakten Grenzserien-Endpunkts 50. Die Coding-Grafik erstreckt sich im Ausdruck über einen Seitenumbruch; dies ist ein Vollarbeitsmappen-Drucklayout und kein Hinweis auf fehlende Daten im Blatt.
- LibreOffice gab beim PDF-Export weiterhin `Could not find platform independent libraries <prefix>` aus, lieferte aber Exitcode 0 und ein lesbares PDF. Dieser Export wurde nur zur Sichtprüfung genutzt; die Funktionsprüfung von E4 erfolgte separat über Calc/UNO.
- Die Calc-MCP-Bereichsaufnahme renderte zunächst ein anderes Blatt und danach eine leere Auswahl; sie wurde daher nicht als Bildnachweis verwendet. Für die Sichtprüfung wurden Seiten 466–467 des direkten PDF-Exports herangezogen.
- V23 und `v23_backup_before_v24` haben denselben SHA-256: `34b00f8759dbcde230e130d5f95ac19fed37a1775c60225344157bc1efa21f12`. V24 ist unverändert. V25 ist eine neue Datei.
- V25: 10 Blätter, 2 Diagramme im letzten Blatt, XLSX-ZIP-Test bestanden. Zwischen V24 und V25 gab es keine Formel- oder Formel-Cache-Abweichung; die 5.291 bestehenden Formelzellen und Ergebnis-Caches blieben identisch. 232 Coding-Hilfsformeln waren bereits in V24 ergänzt.
- Für V25 wurden keine gespeicherten Formel-Fehlerzellen gefunden; die Calc-Prüfkopie aktualisierte E4 und die Hilfswerte wie erwartet.
- `automation/refresh_workbook_20261013.py` wurde korrigiert und mit `py_compile` geprüft, damit künftige Monatsläufe die richtige X-/Y-Reihenfolge schreiben.

## Ergebnis

Die Coding-Grafik und ihre unabhängige Pareto-Kurve sind in V25 vorhanden. Die interaktive E4-Steuerung filtert die Coding-Punkte und setzt deren X-Grenzserie korrekt; bei E4=50 endet die sichtbare Achsenkalibrierung mit automatischen Ticks bei 60.
