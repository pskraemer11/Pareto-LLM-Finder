# Workbook-Review: Zahlenformate und Pareto-Kennzeichnung

Stand: 14.10.2026  
Arbeitsmappe: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v23.xlsx`

## Ergebnis

Die V23-Arbeitskopie setzt die gewünschte Zahlenformatierung um und kennzeichnet im Blatt `OpenRouter Modelle` genau die neun Modelle der AA-Intelligence-/OpenRouter-Taskkosten-Pareto-Frontier aus dem letzten Blatt `AA Intelligence vs OR Kosten`.

Die Zuordnung erfolgte ohne unscharfen Namensabgleich: Diagrammvariante → eindeutige Zeile in `Vergleich Marktplätze` → exakte OpenRouter-Modell-ID → exakte Modell-ID in `OpenRouter Modelle`. Für jeden der neun Punkte war die gesamte Zuordnungskette eindeutig.

| Diagrammbezeichnung | OpenRouter-Modell-ID |
|---|---|
| Ling 3.0 Flash | `inclusionai/ling-3.0-flash` |
| GLM-5.3-Flash | `z-ai/glm-5.3-flash` |
| Solar Mini 4 | `upstage/solar-mini4` |
| GLM-5.3 (Max) | `z-ai/glm-5.3` |
| Claude Haiku 5.5 (Max) | `anthropic/claude-haiku-5.5` |
| MiMo-V2.6-Pro | `xiaomi/mimo-v2.6-pro` |
| Muse Spark 1.3 (Max) | `meta/muse-spark-1.3` |
| Claude Sonnet 5.5 (Max, Default Fallback) | `anthropic/claude-sonnet-5.5` |
| Claude Opus 5.5 (Max, Default Fallback) | `anthropic/claude-opus-5.5` |

Im Blatt `OpenRouter Modelle` stehen die Markierung `JA` und die exakte Diagrammvariante in separaten Spalten; die Zeilen sind zusätzlich hellgrün hinterlegt. Die Markierung bezeichnet die vollständige Frontier-Mitgliedschaft. `E4` begrenzt nur, welche Punkte im Diagrammfenster sichtbar sind; es ändert nicht, welche Modelle Pareto-Mitglieder sind.

## Formatierung

- Numerische Werte grundsätzlich mit einer Nachkommastelle.
- Laufende Nummer und Kontextlänge als ganze Zahlen; die 354 Modellzeilen sind jetzt fortlaufend von 1 bis 354 nummeriert.
- Kosten als US-Dollar mit vorangestelltem `$`: zwei Nachkommastellen, unter $0,05 drei Nachkommastellen. Bei Taskkosten, die mit drei Stellen weiterhin als `$0.000` erschienen, werden sechs Stellen gezeigt, damit ein realer kleiner Betrag nicht als Null dargestellt wird.
- Semantische Datumswerte bleiben Datumswerte und erscheinen als `YYYY-MM-DD`.
- Textzellen verwenden `General`; dadurch bleiben Modell-IDs, Namen und Statusangaben lesbar und werden nicht als Zahlen fehlinterpretiert.
- Die geprüften Tabellenzellen haben dünne Innen- und Außenlinien; Calc-Gitternetzlinien sind in allen zehn Blättern eingeschaltet.

## Datenhinweis

Die ältere Extraktionsnotiz meldete 356 bepreiste Short-Context-Kandidaten, während im aktuellen Katalog 354 OpenRouter-Modell-IDs stehen. Beide Fußnoten nennen diese Abweichung jetzt ausdrücklich. Die zwei nicht enthaltenen Kandidaten wurden nicht geraten oder ergänzt; ihre Ursache bleibt offen und sollte bei einer späteren Quellen-/Abdeckungsprüfung geklärt werden.

## Qualitätssicherung

- V22 blieb unverändert. Das separate V22-Backup ist byte-identisch mit der V22-Ausgangsdatei (SHA-256: `d8306342fc3938feb20cb88fe01290238dd0b4e409d511e3f7fd80191b52827a`).
- V23 lässt sich als XLSX öffnen; ZIP-Prüfung ohne Fehler. Die Datei ist nicht mit dem Windows-Attribut „Schreibgeschützt“ markiert.
- 5.059 Formeln und deren gespeicherte Ergebnisse stimmen mit V22 überein; keine Formel- oder Cache-Abweichung und keine gespeicherten Formel-Fehler gefunden.
- Ein natives XY-Diagramm mit zwölf Serien ist erhalten; die Pareto-Markierung umfasst neun eindeutige OpenRouter-IDs.
- Nachkontrolle der aktiven Tabellenbereiche: keine Zelle mit nicht-dünnem Tabellenrand; keine Textzelle mit einem unerwünschten Zahlenformat.
- `python -m py_compile automation/refresh_workbook_20261013.py` war erfolgreich.
- Der LibreOffice-PDF-Export wurde erfolgreich abgeschlossen. Die reguläre Druckansicht zerlegt die bestehende Arbeitsmappe aufgrund ihrer Druckbereiche auf viele Seiten; eine separate Ein-Seite-je-Blatt-Vorschau zeigte das Diagramm mit Datenpunkten und Pareto-Beschriftungen. LibreOffice gab weiterhin die bekannte Warnung `Could not find platform independent libraries <prefix>` aus, erzeugte aber die Vorschau.
- Das interaktive Verhalten von `E4` wurde in diesem Formatierungs-/Kennzeichnungsdurchlauf nicht erneut per GUI getestet; an Diagrammformeln wurde nichts geändert. Der vorherige V22-Calc-Test zur dynamischen Achsengrenze bleibt davon unberührt.

## Geänderte Projektartefakte

- Arbeitskopie: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v23.xlsx`
- Sicherung der unveränderten V22-Ausgangsdatei: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v22_backup_before_v23.xlsx`
- Wiederverwendbare Formatierungs- und Kennzeichnungslogik: `automation/refresh_workbook_20261013.py`
- Künftige Projektanweisung: `automation/memory.md`

Die aktive Scheduler-/Automation-Definition außerhalb dieses Projektordners wurde nicht geändert.
