# Workbook-Render 20261214_v4 – vollständige Sichtprüfung

Stand der Arbeitsmappe: 2026-12-14; Bericht erstellt: 17.12.2026

## Ergebnis

Der vollständige LibreOffice-Render aller Blätter der aktiven Arbeitsmappe mit den originalen Druckeinstellungen liegt vor: 142 A4-Seiten als PDF, alle Seiten als PNG gerendert und in Kontaktbögen gesichtet, Schlüsselseiten zusätzlich in Vollauflösung. Alle sieben Blätter sind vollständig vertreten, keine Seite ist leer, und das native Diagramm wird mit Punkten, Pareto-Linie, Free-Punkt und Beschriftungen gezeichnet. Die originalen Druckeinstellungen erzeugen jedoch eine stark zergliederte Paginierung: breite Tabellen werden spaltenweise auf viele Seiten verteilt, Titel/Untertitel werden am rechten Seitenrand abgeschnitten, und das Diagramm ist über zwei Seitenfragmente (126 und 130) zerschnitten. Die inhaltliche Struktur ist intakt; die Druckaufteilung ist ein Layout-Befund, keine Beschädigung.

## Ausgangslage

- Geprüfte Datei: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261214_v4.xlsx`
- Größe: 681.811 Byte
- SHA-256: `C68F9C67ED9581291910C51CB3BE74B9A5BF28336736350AEE439C07F500ADFB`
- Hash vor und nach dem Render identisch; die Arbeitsmappe wurde nicht verändert.

## Vorgehen

- LibreOffice Calc headless (`soffice.exe` unter dem Programmverzeichnis aufgelöst), isoliertes `UserInstallation`-Profil unter `%TEMP%\opencode\lo-profile-render-20261214-v4-20261217`; `PYTHONHOME` und `PYTHONPATH` waren im aufrufenden Prozess leer und wurden nicht gesetzt.
- Export mit dem Filter `calc_pdf_Export` und den in der Mappe gespeicherten Druckeinstellungen (keine Änderung von Druckbereich, Ausrichtung, Skalierung oder Seitenumbrüchen).
- `pdfinfo`: 142 Seiten, A4 (595,304 × 841,89 pts), 2.545.395 Byte, PDF 1.7, Creator `Calc`.
- Textgewinnung mit `pdftotext -layout` zur Seitzuordnung; PNG-Render aller 142 Seiten mit `pdftoppm -png -r 100`; sechs Kontaktbögen (5×5) zur vollständigen Durchsicht aller Seiten, Vollauflösung für Schlüsselseiten.

## Seitzuordnung und Seitenbefund

| Blatt | Seiten | Inhalt im Render |
| --- | --- | --- |
| `whichllm - local Bench` | 1–2 | Kopfzeile, Hinweis „LM Studio inventory: not updated; previous rows retained.“, Hardware-Info, „Recommended Models“ mit 10 Modellen; rechte Spalten am Seitenrand angeschnitten. |
| `Benchmarks` | 3–5 | Historische Benchmark- und Quellenblätter; Titel und rechte Spaltenabschnitte am Rand angeschnitten. |
| `Vergleich Marktplätze` | 6–109 | Vollständige Tabelle A–W in Spalten-/Zeilenkacheln; wiederholte Header, grüne `JA`-Zeile und hellblaue `JA (Free)`-Zeile sichtbar (z. B. Seite 8 hellblau, Seite 32 grün); Titel/Untertitel am rechten Rand abgeschnitten (z. B. Seite 6). |
| `AA Intelligence vs OR Kosten` | 110–130 | Tabellen- und Hilfsspalten über mehrere Seiten; Diagramm in zwei Fragmenten: Seite 126 (linker Teil mit Y-Achse 0–80, Punkten, gestrichelter Pareto-Linie, orangem Free-Punkt und Beschriftungen) und Seite 130 (rechter Teil mit den Beschriftungen `GPT-6.1 Terra (Max)` und `GPT-6.2 Sol (Max)` und X-Achse `$5,00`–`$35,00`); dazwischen Seiten 127–129 mit Tabellenspalten. |
| `Kostenprofil OpenRouter` | 131–133 | Logquelle, Zeitraum, Profiltabelle (445 / 36.954 / 37.399 Aufgaben; 1,2 % / 98,8 %; 0,1 % / 99,9 %; Ø 1.031,1 / 6.014,6 uncached Input), Formel- und Abrechnungszeilen; lange Zeilen rechts abgeschnitten. |
| `Datenquellen` | 134–139 | Quellen- und Provenienztabelle (u. a. `aa`, `openrouter-models`, `openrouter-log`, `lmstudio`), abgeschnittene lange Texte; weitere Spalten auf Folgeseiten. |
| `LM Studio Status` | 140–142 | Titel, Status „not updated“ für `model-list.json`, `gguf-liste.txt`, `LM Studio API`, „Blacklist / identity reference“; Konsequenztabelle auf Seite 142. |

- Programmatische Prüfung aller PNGs: keine leere Seite (jede Seite hat sichtbaren Inhalt, keine Seite unter 0,5 % nichtweißer Fläche); 142 PNGs erzeugt.
- Die Seitenzahlen verstehen sich bei unveränderten Original-Druckeinstellungen; die Gesamtzahl und die Seitenaufteilung sind das Ergebnis dieser Einstellungen.

## Befunde und Einordnung

1. **Struktur in Ordnung:** Alle sieben Blätter sind vorhanden und gerendert; Tabellen, Farbmarkierungen, Statuswerte und Diagrammobjekt sind sichtbar. Keine Fehlerdialoge oder fehlenden Blätter im Render.
2. **Paginierung der Original-Druckeinstellungen:** Die breiten Blätter (insbesondere `Vergleich Marktplätze` mit 23 Spalten) werden auf 104 Seiten verteilt; das Blatt `AA Intelligence vs OR Kosten` belegt 21 Seiten, der Rest 17 Seiten. Damit existiert keine einzelne Seite mit der vollständigen Vergleichstabelle oder dem vollständigen Diagramm.
3. **Abgeschnittene Titel/Texte:** Auf mehreren Seiten werden lange Titel, Untertitel und lange Tabelleninhalte am rechten Rand abgeschnitten (z. B. Seiten 1, 3, 6, 110, 131, 134, 140). Das ist eine Folge fehlender Fit-to-Page-/Druckbereichseinstellungen der jeweiligen Blätter.
4. **Diagramm zerteilt:** Der Render bestätigt den früheren 11.12.-Befund: Das Diagramm verteilt sich auf die Seitenfragmente 126 und 130. Beschriftungen im dichten Punktcluster (u. a. `Muse Ember 1.1 (Max)`, `Claude Sonnet 5.5 (Max)`, `DeepSeek V4.1 Flash 1017 (Max)`, `Solar Mini 4.5`) überlagern sich teilweise; die drei rechten Beschriftungen sind auf Seite 130 lesbar.
5. **Gate-Status:** Der vollständige visuelle Nachweis für die aktive `_v4`-Mappe liegt jetzt vor. Die Layoutbefunde sind dokumentiert; eine Verbesserung der Druckeinstellungen (z. B. Querformat/Fit-to-Page/Druckbereiche) wäre eine gesonderte Änderung mit neuer Sichtprüfung und wurde hier nicht vorgenommen.

## Dateien

- PDF: `review/render_20261214_v4/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261214_v4.pdf`
- Textauszug: `review/render_20261214_v4/v4.txt`
- PNG-Seiten: `review/render_20261214_v4/page-001.png` bis `page-142.png`
- Kontaktbögen: `review/render_20261214_v4/contact/contact-01.png` bis `contact-06.png`
- Render-Helfer (gitignored): `staging/render_20261214_v4.ps1`

## Grenzen

- Keine Neuberechnung der Formeln in LibreOffice (`calculateAll()`), keine externe Quellenprüfung und kein Zellvergleich gegen die Vorgängerfassung; geprüft wurde der Render der vorhandenen Mappe mit gespeicherten Werten.
- Die vollständige Durchsicht aller 142 Seiten erfolgte über Kontaktbögen; die Schlüsselseiten wurden in Vollauflösung betrachtet. Historische Blätter (`Benchmarks`, `whichllm - local Bench`) wurden auf Vorhandensein und Lesbarkeit, nicht inhaltlich Blatt für Blatt fachlich geprüft.
