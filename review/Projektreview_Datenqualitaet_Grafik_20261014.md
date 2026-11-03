# Projektreview: Datenqualität und Diagrammsteuerung

**Review-Datum:** 14.10.2026  
**Geprüfte Arbeitsmappe:** `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261014_v21.xlsx`  
**Prüfumfang:** Projektquellen, Refresh-Code, OpenRouter-Logprofil, zentrale Vergleichstabelle, Kostenformeln und OOXML-Struktur des XY-Diagramms.

## Kurzurteil

Der AA-Datenpfad ist für die drei priorisierten Komposit-Indizes sauber: Die 689 Intelligence-, 258 Coding- und 166 Agentic-Werte aus dem Snapshot stimmen für jede eindeutige AA-Modell-ID mit der Arbeitsmappe überein. Die Logkosten lassen sich für die Primärkohorte rechnerisch exakt auf den beobachteten Mittelwert zurückführen; der Gesamtverbrauch von 12,782220 USD liegt 0,002220 USD über der Kontenreferenz von 12,78 USD.

**V21 ist trotzdem kein belastbarer Endstand für die Pareto-/Taskkosten-Auswertung.** Die Obergrenze in E4 ist nicht mit der numerischen Maximalgrenze der X-Achse verbunden. Außerdem werden fehlende OpenRouter-Cache-Read-Preise in der Kostenformel stillschweigend wie 0 behandelt, und ein nicht spezifizierter Reasoning-Effort wird als kompatibler Join akzeptiert. Diese beiden Datenrisiken betreffen unmittelbar die Kostenpunkte, auf denen das Diagramm und seine Pareto-Linie beruhen.

Die Datei enthält strukturell ein XY-Diagramm mit Pareto- und Beschriftungsserien. Das beweist nicht, dass V21 in LibreOffice korrekt gerendert wird oder dass F9 die Werte neu berechnet. Eine aktuelle LibreOffice-Interaktions-/Renderprüfung von V21 wurde in diesem Review nicht ausgeführt; die vorhandenen QA-Artefakte beziehen sich auf frühere Fassungen. Die Nutzerbeobachtung, dass die Grafik nach einer Änderung von E4 nicht wie erwartet skaliert, bleibt daher bestehen und wird durch die Code-/OOXML-Prüfung bestätigt.

## Prüfverfahren und Grenzen

- Read-only-Prüfung; weder V21 noch Refresh-Automation, Snapshots oder Pflichtenheft wurden verändert.
- Die JSON-Snapshots, das vollständige OpenRouter-CSV-Log, die Profil-JSON und die Vergleichsarbeitsmappe wurden mit dem gebündelten Python-/openpyxl-Laufzeitpaket strukturell ausgewertet.
- Das Review-Notebook enthält die wesentlichen Prüfungen erneut und kann vom Projektordner aus ausgeführt werden.
- ZIP-Integrität und openpyxl-Reopen wurden geprüft. Der LibreOffice-GUI-/UNO-Roundtrip, eine erneute Änderung von E4 in Calc und ein visueller Render von genau V21 sind **nicht** Bestandteil dieses Laufs.
- Es wurden keine API-Schlüssel abgefragt oder ausgegeben.

## Datenprofil

| Bereich | Geprüfter Stand | Ergebnis |
|---|---:|---|
| Artificial Analysis | 699 eindeutige Datensätze, 4 Seiten, Indexversion 4.3, `has_more=false` | 689 Intelligence-, 258 Coding-, 166 Agentic-Werte; alle eindeutigen Scorewerte stimmen exakt mit V21 überein |
| OpenRouter-Katalog | 461 eindeutige Modell-IDs, Abruf 13.10.2026 | Die Datenquellen-Tabelle nennt 356 Modelle mit numerischem Input-/Output-Preis; der zentrale Vergleich enthält 356 eindeutige OpenRouter-IDs |
| Zentrale Vergleichstabelle | 900 Modell-/Preiszeilen | 441 AA-only, 254 AA/OpenRouter-Verknüpfungen, 205 OpenRouter-only |
| OpenRouter-Log | 988 vollständige Tokenzeilen, 02.06.–12.10.2026; 16 aktive Tage | Primärkohorte: 980 Aufgaben, davon 739 ohne und 241 mit Cache |
| Kostenprofil | request-count-gewichtet | 0,013042767 USD je Primäraufgabe; Rekonstruktionsresiduum praktisch 0 |
| Kontenabgleich | 12,782220 USD Log gegen 12,78 USD Referenz | Differenz 0,002220 USD, innerhalb der Cent-Toleranz; gespeicherter Status nennt die Logabdeckung technisch unvollständig bis 13.10. |
| Workbook-Struktur | 10 Blätter, eine native XY-Grafik, 12 Serien | XLSX-ZIP gültig; Formeln auf Reopen vorhanden; keine echten gespeicherten Formel-Fehlerzellen gefunden |
| Mathematiktests | MATH-500, AIME 2025, AIME 2026, GPQA Diamond | Alle vier Spalten sind über sämtliche 900 Vergleichszeilen leer |
| LM Studio | Statusblatt mit Stand 13.10.2026 | Lokaler Bestand `not updated`; Inventar fehlt und API war beim dokumentierten Lauf nicht erreichbar |

Die fehlende OpenRouter-Zeile am 13.10. ist laut Nutzerklärung erwartbar, weil die Nutzung an diesem Tag direkt über OpenAI erfolgte. Das erklärt die Endlücke, ersetzt aber nicht die Aktualisierung des gespeicherten Reconciliation-Status bzw. der zugehörigen Erläuterung.

## Befunde

### F1 — Hoch: E4 steuert den Datenfilter, nicht die Maximalgrenze der X-Achse

Die Arbeitsmappe speichert `E4=100`. Die Hilfsformeln in N/O und Y/Z filtern Punkte gegen E4. Die XY-Grafik hat jedoch `x_axis.scaling.max=None` und `x_axis.scaling.min=None`, also automatische Achsengrenzen. Die Hilfszellen P/Q enthalten Grenzwerte, werden aber von keiner Diagrammserie referenziert. Der Refresh-Code kommentiert zunächst, dass eine Grenzserie die Grafik steuere, fügt weiter unten aber ausdrücklich keine solche Serie hinzu.

Damit kann E4 höchstens Punkte aus den Datenbereichen herausfiltern. Es setzt **nicht** die tatsächliche Achsenobergrenze auf E4; die automatische Achse darf auf einen gerundeten „schönen“ Wert skalieren. Außerdem sind die in V21 gespeicherten Hilfswerte ein Snapshot für den gespeicherten E4-Wert und kein dynamischer Achsenbezug. Das stimmt mit der gemeldeten Fehlfunktion überein.

**Belege:** `automation/refresh_workbook_20261013.py`, insbesondere `rebuild_aa_intelligence_cost_chart()` (Zellen C4:E4, Hilfsbereiche N/O und P/Q sowie `scaling.max=None`) und die erzeugten Serienreferenzen; V21 verweist auf N/O und Y/Z, nicht auf P/Q. `automation/memory.md` beschreibt V21 nur als zu testende Fassung; die Erwartung einer Neuberechnung war keine erfolgreiche Abnahme.

**Codepositionen:** `refresh_workbook_20261013.py:914-927`, `1030-1039`, `1073-1078`, `1101-1104`, `1110-1119`, `1153-1158`.

**Folge:** Die Anzeige ist kein verlässlicher Kosten-Schwellen-/Skalen-Dialog. Der Chart kann Punkte ausblenden, ohne den gewünschten numerischen Achsenbereich einzuhalten; das macht Vergleiche zwischen Eingaben missverständlich.

**Abnahme für eine spätere Reparatur:** E4 von 100 auf 50 ändern und neu berechnen; dabei sowohl den maximalen Diagramm-X-Wert als auch die gefilterten Punkte prüfen. Danach speichern, schließen, erneut öffnen und in LibreOffice prüfen, dass Datenpunkte und Pareto-Linie sichtbar bleiben. Falls die Achse exakt auf E4 enden soll, muss ein Mechanismus die Achseneigenschaft selbst aktualisieren; eine bloße FILTER-Formel reicht dafür nicht. Alternativ muss E4 ausdrücklich nur als Datenfilter benannt werden.

### F2 — Hoch: Fehlender Cache-Read-Preis wird in Taskkosten wie 0 behandelt

In der Vergleichstabelle fehlen OpenRouter-Cache-Read-Preise in **46 von 254** AA/OpenRouter-Zeilen (18,1 %; 37 eindeutige OpenRouter-Modell-IDs). Über alle OpenRouter-Preiszeilen fehlen sie in 132 von 459 Zeilen. Die sichtbare Taskkostenformel wird trotzdem für alle 254 verknüpften Zeilen erzeugt. Eine leere Preiszelle wird bei der Tabellenrechnung wie 0 verwendet; im Diagrammhelfer setzt `cached_read_price = ... or 0` fehlende Werte ausdrücklich auf 0.

Die Kostenprofile enthalten in der Cache-Kohorte im Mittel rund 100.219 Cache-Token je Aufgabe. Wenn der Cache-Read-Preis nicht belegt ist, ist der Cachekostenanteil daher nicht nachgewiesen. „Nicht angegeben“ darf nicht ohne belastbare Quellsemantik als kostenlos interpretiert werden.

**Folge:** Für bis zu 46 der aktuell relevanten Kostenpunkte können die OpenRouter-Taskkosten und damit Rangfolge/Pareto-Lage zu niedrig sein. Das widerspricht der dokumentierten Regel, fehlende Preiskomponenten leer bzw. `unverified` zu lassen.

**Codepositionen:** `refresh_workbook_20261013.py:348-357`, `412-418`, `987-994`.

**Empfehlung:** Kostenwert nur dann als verifiziert ausgeben, wenn alle im Profil verwendeten Preisbestandteile bekannt sind oder die API explizit belegt, dass die fehlende Komponente nicht unterstützt wird bzw. nicht anfällt. Andernfalls Taskkosten als `unverified` markieren und aus der Pareto-Auswertung ausschließen; kein stilles 0.

### F3 — Hoch: Effort-Wildcard vererbt Preise zwischen Modellvarianten

Die Identitätsfunktion `compatible_effort()` akzeptiert einen Match, wenn der Effort auf einer Seite `unspecified` ist. Das ist in V21 bei **243 von 254** verknüpften Zeilen der Fall (95,7 %). **54 von 151** eindeutigen OpenRouter-Modell-IDs sind jeweils mehreren AA-Slugs zugeordnet; ein OpenRouter-Modell wird in einzelnen Fällen auf bis zu fünf AA-Effort-Varianten abgebildet. Beispiele sind `openai/gpt-6-astra` zu Basismodell sowie low/medium/high/xhigh und `anthropic/claude-opus-5.5` zu mehreren Effort-Stufen.

Die AA-Scores selbst sind korrekt übertragen; problematisch ist die Preiszuordnung. Die Preis-ID enthält den Effort nicht, während die AA-Variante ihn enthält. Der Refresh kennzeichnet solche Fälle zwar im Text als „effort unspecified on one side“, benutzt sie aber trotzdem zur Berechnung von Taskkosten und Chartpunkten.

**Folge:** Die Rangfolge vergleicht in vielen Zeilen keine nachweislich identische Effort-Variante. Die Kostenwerte sind dafür nicht als verifiziert anzusehen.

**Codepositionen:** `refresh_workbook_20261013.py:163-165`, `185-195`, `671-685`.

**Empfehlung:** Effort nur bei beidseitig gleichem, belegtem Wert matchen; beidseitig nicht spezifiziert darf als Basismodell matchen. Einseitig fehlender Effort bleibt `unverified` und darf keine Preisübernahme auslösen. Ausnahmen nur mit dokumentierter, modellgenauer Evidenz.

### F4 — Mittel: Kostenprofil ist ein Gesamt-Nutzungsmix, kein Coding-/Agentic-spezifisches Profil

Die Logauswertung ist für den untersuchten Zeitraum intern konsistent: 739 cachefreie und 241 cacheaktive Primäraufgaben werden nach Anfragezahl gewichtet; daraus wird der beobachtete mittlere Primärpreis exakt rekonstruiert. Das ist ein valides **Szenario für den protokollierten Gesamtnutzungsmix**.

Es sind aber 16 aktive Tage über gut vier Monate, keine vollständige Abdeckung eines Monats. Das Profil ist nicht nach Coding, Agentic Coding, Modell, Promptklasse oder Einsatzart getrennt. Dieselbe mittlere Aufgabenstruktur wird für alle Modelle verwendet. Die Kosten je Aufgabe sind daher keine universelle oder agentic-spezifische Leistungskennzahl.

**Empfehlung:** Im Diagramm und in der Arbeitsmappe sichtbar als „OpenRouter-Gesamtnutzungsmix, Logzeitraum 02.06.–12.10.2026“ bezeichnen. Wenn Coding- und Agentic-Ranglisten Kaufentscheidungen steuern, getrennte, nachvollziehbar klassifizierte Profile erheben oder die Ergebnisse ausdrücklich als Szenario kennzeichnen.

### F5 — Mittel: Mathematik-Einzelbenchmarks und HF-Fallback fehlen vollständig

Die AA-Snapshot-Schemafelder enthalten die drei priorisierten Komposit-Indizes, aber keine Einzelwerte für MATH-500, AIME oder GPQA Diamond. In V21 sind die vier zugehörigen Benchmarkspalten in allen 900 Zeilen leer. Im `data/`-Bestand liegt kein Hugging-Face-Evaluationssnapshot; der Refresh lädt bzw. verarbeitet in diesem Lauf keinen HF-Fallback.

Das ist besser als Scores aus anderen Benchmarks zu schätzen oder Kompositwerte umzuetikettieren; es lässt aber die im Pflichtenheft gewünschten ergänzenden Mathematikvergleiche unerfüllt. Die AA-Kompositwerte bleiben vorrangig und sind separat korrekt.

**Empfehlung:** Entweder einen konkreten, reproduzierbaren HF-/Primärquellenpfad für exakte Modellvarianten ergänzen, oder die Einzelbenchmarkspalten sichtbar als „nicht erhoben / unverified“ kennzeichnen und den aktuellen Umfang ausdrücklich auf AA-Komposit-Indizes begrenzen.

### F6 — Mittel: Lokaler LM-Studio-Bestand ist nicht aktuell abgeglichen

Das Blatt `LM Studio Status` dokumentiert für den Lauf vom 13.10.2026 fehlende Inventardateien und einen nicht erreichbaren lokalen API-Endpunkt. Die früheren lokalen Zeilen blieben erhalten, sind aber kein bestätigter aktueller Bestand. Das Workbook selbst markiert dies als `not updated` und den Lauf als partiell; die Statusbehandlung ist transparent, der Vergleich als Ganzes aber unvollständig.

**Empfehlung:** Vor einer Gesamtauswertung den lokalen Bestand erneut erfassen und mit der vorgesehenen Blacklist-/Modellidentitätslogik reconciliieren. Bis dahin lokale Zeilen sichtbar als veraltet/nicht aktualisiert abgrenzen.

### F7 — Mittel: Kein erfolgreicher V21-Reopen-/LibreOffice-Rendernachweis; Formelwerte fehlen überwiegend im gespeicherten XLSX

Die XLSX-Datei besteht den ZIP-Test und lässt sich mit openpyxl öffnen. Sie enthält 5.752 Formeln, aber **5.250 Formeln ohne gespeichertes Ergebnis**. Das betrifft unter anderem alle Taskkostenformeln der zentralen Tabelle. Für den Chart wurden 239 numerische Hauptserienwerte und 10 Pareto-Werte in Arbeitsblattzellen zwischengespeichert; die Diagramm-XML selbst enthält keine numerischen Serien-Caches. `calcMode=auto` und `fullCalcOnLoad=true` fordern eine spätere Neuberechnung an, belegen aber nicht, dass diese in Calc erfolgt oder dass die Diagrammserien dabei aktualisiert werden.

Die vorhandenen Render-/QA-Artefakte in `qa/` und der Bericht `review/workbook_chart_fix_20261014_v19.md` enden bei V19/V20 bzw. beschreiben V21 als noch zu testende Fassung. Für genau V21 wurde hier weder Calc neu berechnet noch die Grafik exportiert oder interaktiv mit E4 getestet. Es wurden keine echten gespeicherten Formel-Fehlerzellen gefunden; fehlender Ergebnis-Cache ist nicht gleichbedeutend mit einer Formel-Fehlermeldung, schränkt aber die unabhängige Prüfung und die Darstellung in Nicht-Neuberechnungs-Viewern ein.

**Empfehlung:** V21 nach jeder gezielten Änderung in einer Arbeitskopie mit LibreOffice öffnen, neu berechnen, speichern, erneut öffnen und sowohl Formelwerte als auch PNG/PDF der Grafik prüfen. Die Benutzeraktion E4=100 → 50 → F9 muss Bestandteil des Abnahmetests sein. Keine Annahme „dynamisch“ nur aus Formeln oder Berechnungsflags ableiten.

### F8 — Niedrig bis mittel: Projektmanifest und Reviewstand sind älter als V21

`PROJECT_MANIFEST.md` trägt den Stand 13.10.2026, beschreibt V2 vom 13.10. als kanonische Mappe und nennt 462 OpenRouter-Katalogmodelle. Der gespeicherte OpenRouter-Snapshot vom 13.10. enthält 461 IDs, und die aktuelle Zielmappe V21 vom 14.10. ist im Manifest nicht als aktueller Prüfgegenstand nachgeführt. Der Diagrammbericht heißt weiterhin `workbook_chart_fix_20261014_v19.md`; seine Aussage, V21 „soll“ sich dynamisch neu berechnen, ist keine bestandene V21-Abnahme und wird durch die Nutzerbeobachtung widerlegt.

Im `workbook/`-Ordner liegen viele Fassungen, Backups und Testdateien von V16 bis V21; das Projekt besitzt kein Git-Arbeitsverzeichnis. Ohne klaren aktuellen Pointer ist Verwechslungsgefahr vorhanden.

**Empfehlung:** Nach einer erfolgreichen Reparatur Manifest, Prüfreport und Automation gemeinsam auf genau eine kanonische Dateiversion aktualisieren; bisherige Versionen eindeutig als unveränderliche Backups/Teststände markieren. Im Manifest die Snapshotzahlen maschinell aus den Snapshots beziehen.

### F9 — Niedrig: Ein OpenAI-Preistab bleibt außerhalb des aktuellen Vergleichsumfangs erhalten

V21 enthält weiterhin ein separates Blatt `OpenAI_ChatGPT` mit 55 Zeilen und 16 Spalten. Es ist nicht Teil des zentralen Vergleichs `Vergleich Marktplätze`, dessen Anbieterumfang auf OpenCode Zen und OpenRouter begrenzt ist. Das ist daher kein nachgewiesener Fehler in der Pareto-Tabelle, kann aber bei der Nutzung der Gesamtmappe den Eindruck erwecken, OpenAI-Direktpreise gehörten weiterhin zum aktiven Vergleich.

**Empfehlung:** Das Blatt als historisch/außerhalb des Vergleichsumfangs sichtbar markieren oder bei einer späteren, layoutbewussten Bereinigung bewusst entfernen. Nicht stillschweigend in die aktuelle Auswertung einbeziehen.

## Konformitätsmatrix

| Anforderung | Urteil | Begründung |
|---|---|---|
| AA Intelligence/Coding/Agentic als priorisierte Komposit-Indizes | **Erfüllt** | 100 % exakte Übernahme der eindeutigen Scorewerte aus Snapshot v4.3 |
| OpenRouter liefert Modell-/Preisdaten, keine aktiven OR-Benchmarks | **Erfüllt** | Zentrale Tabelle bezieht Benchmarks aus AA; OR liefert Katalogpreise |
| Exakte Modellidentität inkl. Reasoning-Effort | **Nicht erfüllt** | Effort-`unspecified` wird als Wildcard zur Preiszuordnung verwendet |
| Nachvollziehbare empirische Taskkosten | **Teilweise erfüllt** | Gesamtmittel reproduziert; fehlende Cachepreise werden als 0 behandelt und Profil ist nicht nach Taskklasse getrennt |
| Mathematik-Einzelbenchmarks / zulässiger HF-Fallback | **Nicht erfüllt** | Vier Benchmarkspalten vollständig leer; kein HF-Evaluationsimport im aktuellen Projektlauf |
| LM-Studio-Bestand aktuell abgeglichen | **Nicht erfüllt / transparent partiell** | Status `not updated`, alter Bestand bleibt sichtbar |
| Grafik mit Pareto-Linie und Pareto-Namen | **Strukturell vorhanden, Anzeige nicht aktuell verifiziert** | 12 XY-Serien und Labels vorhanden; keine V21-LibreOffice-Abnahme |
| E4 aktualisiert die X-Achsengrenze | **Nicht erfüllt** | Achsenmaximum ist automatisch; E4 filtert nur Formelpunkte und ist nicht an die Achse gebunden |
| Workbook-Integrität | **Teilweise erfüllt** | XLSX-ZIP und openpyxl-Reopen bestanden; Calc-Roundtrip/Render von V21 fehlt |

## Empfohlene Reihenfolge vor einer Produktionsfreigabe

1. Preiszuordnung fail-closed machen: keine Effort-Wildcards und keine Taskkosten bei fehlendem Cache-Read-Preis ohne expliziten Beleg.
2. Diagrammsteuerung fachlich festlegen: E4 als Datenfilter oder exakte Achsenobergrenze. Für Letzteres die tatsächliche Chart-Achse zur Laufzeit aktualisieren und durch E4=100/50 in Calc testen.
3. V21 (oder die nächste Arbeitskopie) in LibreOffice neu berechnen, speichern, wieder öffnen und Chart-/Pareto-Render visuell bestätigen.
4. Kosteninterpretation als protokollierten Gesamtnutzungsmix kennzeichnen; taskklassenspezifische Aussagen erst nach getrennter Datenerhebung.
5. HF-Mathematik-Fallback und aktuelles LM-Studio-Inventar ergänzen oder beide Bereiche sichtbar als offene Teilabdeckung belassen.
6. Projektmanifest, Review und Versions-Pointer erst nach bestandener Prüfung auf den tatsächlichen aktuellen Dateistand bringen.

## Reproduzierbarkeit

Die auswertbaren Prüfungen sind im Notebook `review/Projektreview_Datenqualitaet_Grafik_20261014.ipynb` abgelegt. Die drei Codezellen wurden mit dem gebündelten Python-3.12-Interpreter nacheinander ausgeführt und bestanden ihre Assertions. Das Notebook liest ausschließlich die vorhandenen Snapshots und V21. Die Mappe, Logs und Snapshots wurden nicht geändert.
