# Workbook-Refresh 2026-10-13

## Ergebnis

Status: `PARTIAL_SUCCESS`

Die geprüfte Arbeitsmappe wurde im kanonischen Projektordner aktualisiert. Die externe Veröffentlichungsdatei unter `$HOME\Documents\Computer+Handy\AI-Grundsatz_u_Prompting\Preise (Online)\` wurde bewusst nicht verändert.

Die OpenRouter-Abrechnung gilt für diesen Lauf als fachlich abgeglichen: Der Log enthält Daten bis einschließlich 12.10.2026. Für den 13.10.2026 sind keine OpenRouter-Zeilen zu erwarten, weil der aktuelle Chat direkt über OpenAI geführt wurde. Der Logwert beträgt 12,782220 USD gegenüber der Nutzerreferenz von 12,78 USD; die Differenz von 0,002220 USD liegt innerhalb der Cent-Rundung.

`PARTIAL_SUCCESS` betrifft ausschließlich den lokalen LM-Studio-Bereich: Die beiden vorgesehenen Inventardateien waren nicht vorhanden und die lokalen API-Endpunkte nicht erreichbar. Die vorhandenen lokalen Zeilen wurden deshalb nicht überschrieben oder als aktuell ausgegeben.

## Aktualisierte Datenbereiche

| Bereich | Ergebnis |
|---|---|
| Artificial Analysis | 699 aktuelle Free-API-Datensätze, 4.3, vollständig über 4 Seiten geladen; 60 Varianten mit Intelligence Index > 40 in den zentralen Vergleich übernommen |
| OpenRouter Modell-/Preis-API | 462 Modelle, davon 15 aktuelle `:free`-Varianten |
| OpenRouter AA-Fallback | 607 Benchmarkzeilen über Intelligence 347, Coding 152 und Agentic 108; `benchmark_source=artificial-analysis` und `transport_source=openrouter` getrennt |
| OpenCode Zen | 104 Preiszeilen aus der offiziellen Preistabelle |
| Zentraler Vergleich | 75 Zeilen: 60 AA-Auswahlzeilen plus 15 OpenRouter-Free-Varianten |
| Kostenprofil | 988 gültige Logzeilen; zwei empirische Profile für ohne Cache und mit Cache; sichtbare Token-/Preisformel |
| LM Studio | `not updated`; lokale Bestandszeilen unverändert beibehalten |

Die Benchmarkgruppen Intelligence, Coding und Agentic aus Artificial Analysis haben Vorrang. Knowledge bleibt außerhalb des aktiven Vergleichs. MATH-500, AIME 2025/2026, GPQA Diamond und HF MATH Level 5 bleiben getrennte Felder und werden nur bei exakter Quellen-/Variantenübereinstimmung befüllt; fehlende Werte bleiben leer.

## Kostenprofil

Die gewichtete Primärkostenrelation beträgt 0,013043 USD je Aufgabe. Das Workbook verwendet die beobachteten Profile ohne Medianersatz:

- ohne Cache: 739 Primärzeilen, 0,012407 USD je Aufgabe;
- mit Cache: 241 Primärzeilen, 0,014993 USD je Aufgabe;
- Rekonstruktionsresiduum: 0.

`cost_cache` wurde nicht als positiver Cachepreis interpretiert, sondern als signiertes Kosten-Adjustment. Die Preis-/Tokenformel ist im Blatt `Kostenprofil OpenRouter` dokumentiert.

## Dateien und Prüfnachweis

- Kanonische Projektmappe: `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx`
- Datierte Arbeitskopie: `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013.xlsx`
- Backup des vorherigen kanonischen Stands: `workbook\Preisvergleich OpenCode Go+Zen, Marktplätze.backup_20261013.xlsx`
- LibreOffice-PDF-Render: `review\render_20261013\Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261013.pdf`
- Laufskript: `automation\refresh_workbook_20261013.py`

SHA-256:

- aktualisierte und kanonische Mappe: `D4EBC2E7D6D80B12CF38B95DE2F59396A3DC591B163AF362DE5B7DCDD906DDBB`
- Backup/vorheriger Stand: `262EC7DCF0E4426821FE704C1C2DA1FD89CC4A9A1E8E27742E2C742C766AE524`
- AA-Snapshot: `057296159482FBFA1263F87F8F5A2214013EEAA9F8EAF32D854471C597117326`
- OpenRouter-Modellsnapshot: `99395283864329DDEC4724239650E5AD24BE0742B2D30319B54BE367024A42B4`
- OpenRouter-AA-Benchmarksnapshot: `5E2F844E8CA5C798B193AEB1D701785E16509FF7BCE58614AC8E5A7524C0F13A`
- OpenCode-Zen-Preissnapshot: `078A9CF0F51CF22AAC29D807906781F2C30A9C861DF824B2D3D1665C8FDE8BAD`
- PDF-Render: `F039CD211E806837F19B5BE651D5B35960A268768369EC2FF1FFCCDEDBD717F9`

Durchgeführte Gates: Python-/Ruff-Prüfung des Refresh-Skripts, Reopen mit `openpyxl`, 256 Formeln ohne Formel-Fehlertoken, ZIP-Integrität (`testzip=None`), LibreOffice-XLSX-Roundtrip mit erfolgreicher Formelneuberechnung, PDF-Erzeugung und visuelle PNG-Kontrolle. Die aktualisierte Arbeitskopie und die kanonische Projektmappe sind byte-identisch; das Backup und die externe Veröffentlichungsdatei sind byte-identisch mit dem vorherigen Stand.
