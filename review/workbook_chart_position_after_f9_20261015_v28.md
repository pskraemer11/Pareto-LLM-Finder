# Diagrammposition nach E4-Neuberechnung – V28

Stand: 15.10.2026

## Ergebnis

Die Coding-Grafik ist in V28 wieder direkt neben der Intelligence-Grafik verankert. Eine getrennte Calc-Kopie mit E4=50 wurde neu berechnet, gespeichert und erneut geöffnet. Beide Diagramme und ihre Datenreihen blieben erhalten. Die Originaldatei V27 wurde nicht überschrieben.

## Befund und Ursache

V27 enthielt weiterhin beide Diagrammteile und alle Datenreihen. Der Fehler lag in den Zeichenankern: Der Intelligence-Plot war in den ausgeblendeten Hilfsspalten O:AN verankert, während der Coding-Plot an AO begann. Beim LibreOffice-Roundtrip wurden die ausgeblendeten Spalten auf den sichtbaren Bereich zusammengeschoben. Dadurch landeten beide Diagramme auf derselben sichtbaren X-Position; Calc verschob das Coding-Diagramm weit nach unten. Die Daten waren nicht gelöscht, das Diagramm lag nur außerhalb des zunächst sichtbaren Bereichs.

In V27 standen nach dem Calc-Speichern beide Diagramme in der sichtbaren Spalte AO; die Anker lagen ungefähr bei Zeile 2 und Zeile 97. Die Grafikansicht nach E4-Änderung konnte deshalb den Eindruck erwecken, das Coding-Diagramm sei verschwunden.

## Korrektur

- `automation/refresh_workbook_20261013.py` verankert Intelligence bei `AO5` und Coding bei `AZ5`, also außerhalb der ausgeblendeten Hilfsbereiche.
- `automation/apply_calc_xy_labels.py` richtet die zwei nativen Calc-Zeichenobjekte nach der Neuberechnung per UNO-DrawPage nebeneinander aus (25 mm Abstand). Der Diagrammzugriff verwendet `getFirstDiagram()`, damit die chart2-Koordinatensysteme nach dem XLSX-Import erreichbar bleiben.
- V28 wurde als neue Datei aus V27 erzeugt. E4=30 sowie die bestehenden Preise, Scores, Formeln, Pareto-Kennzeichnungen und Achsenformate blieben erhalten.

## Prüfungen

| Prüfung                             | Ergebnis                                                                                                                                                                                                        |
| ----------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| V27-Eingabe und Backup              | Byte-identisch; SHA-256 `71DA1800EBC30C05615AD839944DC8CAC773947ADF2F2B5C0960B471B4258F68`                                                                                                                      |
| V28 Calc-/XLSX-Reopen               | 2 native XY-Diagramme, 12 Intelligence- und 10 Coding-Serien                                                                                                                                                    |
| Sichtbare Anker V28                 | Intelligence `AO`, Coding `BA`, beide ab derselben Zeile; keine Überlagerung                                                                                                                                    |
| Dynamik E4=30                       | 142 Intelligence- und 68 Coding-Punktpaare im Plotbereich; Grenzwert 30                                                                                                                                         |
| Dynamik E4=50, getrennte Calc-Kopie | 179 Intelligence- und 90 Coding-Punktpaare; Grenzserie endet exakt bei 50                                                                                                                                       |
| Calc-Titel/Serien nach E4=50        | „AA Intelligence Index vs. OpenRouter-Task-Kosten“ (12 Serien) und „AA Coding Index vs. OpenRouter-Task-Kosten“ (10 Serien)                                                                                     |
| XLSX-Struktur                       | ZIP-Test bestanden; 5.510 Formeln, keine gespeicherten Formel-Fehler                                                                                                                                            |
| Visueller Calc-Render               | Einseitiger A3-Landschafts-PDF-Export zeigt beide Diagramme, Punkte, Pareto-Beschriftungen und USD-X-Achsen. Calc rundet den sichtbaren Tickbereich bei E4=50 bis 60, der Grenzserien-Endpunkt bleibt exakt 50. |

Der separate PNG-Capture-Endpunkt ignorierte bei diesem Test die Blattangabe und gab ein anderes Tabellenblatt aus. Diese Ausgabe wurde nicht als QA-Nachweis verwendet; stattdessen wurde der genaue Teststand über Calc/UNO auf das Diagrammblatt begrenzt und als PDF gerendert.

## Dateien

- Ergebnis: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v28.xlsx`
- Backup: `backups/20261015/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v27_backup_before_v28.xlsx`
- E4=50-Regressionstest: `review/qa/v28_e4_50_recalc_test_20261015.xlsx`
- Visueller QA-Export: `review/qa/v28_e4_50_chart_visual_qa_20261015.pdf`
