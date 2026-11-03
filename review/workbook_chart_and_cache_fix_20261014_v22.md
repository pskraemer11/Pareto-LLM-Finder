# Workbook-Nachbesserung: Achsengrenze und Cache-Read-Preise

Stand: 2026-10-14  
Ergebnisdatei: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v22.xlsx`  
Ausgangsdatei: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v21.xlsx`

## Änderungen

1. **X-Achse / E4:** Die Arbeitsanweisung erzeugt nun eine dynamische XY-Grenzserie, deren Endpunkte direkt mit `C4/E4` und `G4/I4` verbunden sind. Die Punkte außerhalb des Bereichs werden zusätzlich ausgefiltert. Das Diagramm bezieht ausdrücklich auch die ausgeblendeten Hilfszellen ein (`plotVisOnly=0`); andernfalls kann Calc trotz korrekter Zellbezüge einen leeren Diagrammrahmen zeigen. Da die Achsenskalierung automatisch bleibt, darf Calc den sichtbaren Tick-Maximalwert passend runden: bei `E4=100` wurde 120, bei `E4=50` wurde 60 angezeigt. Der relevante Grenzpunkt selbst wechselte nach Neuberechnung jeweils exakt von 100 auf 50.

2. **Fehlender Cache-Read-Preis:** Wenn das empirische Cache-Profil Cache-Tokens enthält, ist ein fehlender Cache-Read-Preis kein Nullpreis. Die Taskkostenformel liefert dann einen leeren/unverifizierten Wert und der Status weist auf den fehlenden Preis hin. Die betreffende Zeile wird nicht für Diagramm und Pareto-Grenze verwendet. Ein explizit numerischer Preis von `0` bleibt dagegen als echter Nullpreis zulässig.

## Befund und Prüfergebnis

- Im Vergleichsblatt sind 132 preisbehaftete OpenRouter-Zeilen ohne numerischen Cache-Read-Preis; 46 davon liegen zugleich in den 254 AA/OpenRouter-Zuordnungen. Alle 132 bleiben bei einem cache-aktiven Aufgabenprofil ohne berechnete Taskkosten und erhalten einen erklärenden Status. Es wird kein Preis imputiert.
- Die Diagramm-Datenbasis enthält 208 Kandidatenzeilen mit numerischem AA Intelligence Index und verifizierbaren Taskkosten sowie 9 Pareto-Kandidaten. Bei der gespeicherten Einstellung `E4=100` sind davon 196 Hauptpunkte innerhalb der sichtbaren Grenze; die übrigen werden durch den Grenzwert ausgefiltert. Die 46 fehlenden Cachepreise können Kosten und Pareto-Lage nicht mehr künstlich verbessern.
- Calc-Prüfung an einer Arbeitskopie: `E4=100` ergab für die Grenzserie `(0,100)`, `E4=50` ergab `(0,50)`; nach Rückstellung auf den vorherigen Testwert wurde `(0,50)` wieder angezeigt. PDF-Exporte der beiden Skalen bestätigten passend gerundete obere Tick-Werte 120 und 60.
- In derselben Calc-Arbeitskopie wurden die 208 Hauptserienpositionen und 9 Pareto-Positionen geladen. Die fehlende Cache-Preisformel ist leer dargestellt und wird nicht als Modellpunkt genutzt.
- Die V22-Arbeitsmappe wurde durch openpyxl geladen und von LibreOffice einmal neu berechnet/gespeichert. Danach: 10 Tabellenblätter, ein XY-Diagramm mit 12 Serien, `plotVisOnly=0`, dynamische Grenzserienbezüge `P214:P215`/`Q214:Q215`, 5.059 Formeln, keine gecachten Excel-Fehler, ZIP-Test fehlerfrei.
- Eine weitere frische isolierte Calc-Neuöffnung nach dem Speichern ließ sich auf diesem Rechner nicht abschließen: LibreOffice erzeugte einen Crash-Dump; der bereits laufende UNO-Connector wies den separaten Öffnungsversuch ebenfalls zurück. Daher ist genau dieser letzte Reopen-Schritt für die gespeicherte V22-Datei `qa_pending`. Die GUI-Änderungsprüfung erfolgte auf einer zuvor identischen Testkopie; die unabhängigen XLSX-/ZIP-Prüfungen beziehen sich auf V22.
- V21 wurde nicht überschrieben. Eine dateibasierte Hash-Prüfung konnte nicht erneut ausgeführt werden, weil V21 beim Prüfschritt von LibreOffice geöffnet/gesperrt war; die vor der Bearbeitung angelegte Sicherung bleibt erhalten.

## Effort-Varianten: pragmatische Folgeentscheidung

Keine unscharfe oder wildcard-basierte Vererbung einführen. Preis und Benchmark sollten getrennte Identitäten behalten: OpenRouter-Preis zunächst an die exakte OpenRouter-Modell-ID, AA-Benchmark an die exakte AA-Effort-Variante. Zusammenführen nur bei ausdrücklich übereinstimmendem Effort oder über eine kleine, manuell freigegebene Alias-Tabelle mit Primärbeleg, Begründung und Prüfdatum. Statuswerte `exact`, `approved alias` und `unresolved` machen die Entscheidung sichtbar; `unresolved` bleibt aus Taskkosten/Pareto heraus. So kann ein Preis einer nicht ausgewiesenen `low`-/`high`-Variante nicht stillschweigend auf mehrere Varianten übertragen werden.

## Reproduzierbarkeit

- Refresh-Code: `automation/refresh_workbook_20261013.py`
- Vorherige Version des Codes: `automation/refresh_workbook_20261013.before_axis_cache_fix_20261014.py`
- Byte-Erhalt der V21-Sicherungsdatei war vor dem abschließenden LibreOffice-Roundtrip bestätigt. Während des letzten Prüfschritts war die Quelle V21 gesperrt und wurde nicht verändert.
