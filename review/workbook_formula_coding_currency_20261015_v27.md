# Workbook-Fix: Kostenprofil, AA Coding Index und Diagramm-Währung

## Ergebnis

Die geprüfte Arbeitskopie ist `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v27.xlsx`.
V27 basiert auf V26; das Backup `backups/20261015/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261015_v26_backup_before_v27.xlsx` war vor der Diagrammkorrektur byte-identisch zu V26 (SHA-256 `a23b92adc557265d69a6ff567ff7888037770673e8ca442d02fc15475a51a8c8`).

## Änderungen

- `Kostenprofil OpenRouter`: gewichtete Ergebnisse und Kostenanteile sind wieder Formeln statt fest eingetragener Summen. Die Aufgabenanteile in C8/C9 bleiben numerische Eingaben für die Taskkosten-Berechnung.
- `AA Intelligence vs OR Kosten`: Spalte E heißt `AA Intelligence Index`; daneben ergänzt Spalte F `AA Coding Index`. Coding-Werte verweisen auf die AA Coding-Werte in `Vergleich Marktplätze`; fehlende Werte bleiben leer.
- Erste Grafik: X-Achse im US-$-Format mit zwei Nachkommastellen. Die zweite Grafik verwendet ebenfalls US-$.
- Die Nachbearbeitung `automation/apply_calc_xy_labels.py` setzt das Format der ersten X-Achse nach dem Calc-Speichervorgang mit einem begrenzten OOXML-Patch erneut. Calc hatte dieses Format beim Roundtrip auf `General` zurückgesetzt.

## Validierung

- Formel-Cache aus Calc: 980 Aufgaben; Aufgabenanteil 1,000; Kostenanteil 1,000; beobachtete Gesamtkosten `$12.781912`; gewichtete Ist-Kosten `$0.0130427673` je Aufgabe.
- 208 Zeilen im Intelligence/Coding-Blatt; 109 numerische Coding-Werte und 99 leere/nicht verfügbare Coding-Werte. Alle 208 Coding-Formeln sind auf die entsprechende AA-Zeile verknüpft; 0 Abweichungen.
- Zwei native XY-Diagramme erhalten; beide X-Achsen tragen ein nicht quellgebundenes US-$-Zahlenformat.
- ZIP-Integrität bestanden; 0 echte Excel-Formelfehler-Tokens. Bei der Prüfung wurden Überschriften mit `#` nicht als Fehler gewertet.
- `py_compile`, Ruff und ein In-Memory-Neuaufbau des Diagrammblatts bestanden. Der Neuaufbau ergab 208 Intelligence-Zeilen, 109 Coding-Zeilen und 7 Coding-Pareto-Punkte.
- Smoke-Test des OOXML-Nachpatches ausgehend von `General`: nur `xl/charts/chart1.xml` änderte sich; das ZIP blieb lesbar.
- V27 ließ sich in Calc und im isolierten Headless-PDF-Export öffnen. Die Dollar-Ticks sind im Export sichtbar. Der Export umfasst 475 Seiten; die Diagramme werden im Drucklayout über Seiten aufgeteilt, daher ist dies kein sauberer Ein-Seiten-Druckbeleg. Der Calc-PNG-Helfer lieferte ein falsches Tabellenblatt und wurde nicht als visueller Nachweis verwendet.
- Die von Codex geöffnete V27-Sitzung wurde ohne Speichern geschlossen; V27 ist nicht mehr in der Calc-Dokumentliste des MCP-Servers geöffnet.

