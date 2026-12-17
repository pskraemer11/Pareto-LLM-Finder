# Workbook-Refresh 2026-12-17 – Smoke-Live-Test

Laufdatum: 2026-12-17; erster Live-Lauf 17:46 Europe/Berlin, Korrektur-Neulauf offline 18:2x Europe/Berlin. Lauf-ID: `manuell` (direkt über `automation/refresh_workbook.py`, nicht über `automation/start_monthly_run.ps1`). Status: `PARTIAL_SUCCESS` (LM Studio `not updated`).

## Ergebnis

Der Live-Lauf hat die Quellen über die APIs geladen und eine datierte Arbeitsmappe erzeugt. Die erste Fassung `_v2` enthielt einen Matching-Fehler: Die AA-Variante „DeepSeek V4.1 Flash 1214 (Max)“ (Intelligence 41) wurde wegen ihres versionlosen AA-Slugs `deepseek-v4-1-flash` auch den älteren OpenRouter-Varianten `-1017` (Intelligenz 32) und `-1017:tee` sowie der alten Fassung `deepseek-v4.1-flash` (0910) zugeordnet; dieselbe Verwechslung traf `DeepSeek V4 Pro 0813`. Behoben in `refresh_workbook.aa_identity`: Wenn der AA-Name gegenüber dem Slug ein rein numerisches Release-Suffix trägt (z. B. `1214`), wird dieser spezifischere Schlüssel verwendet. Der korrigierte Neulauf gegen dieselben Snapshots erzeugte `_v3`; `_v2` bleibt als dokumentierter Zwischenstand liegen und ist überholt.

## Dateien und Hashes

- Quelle: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261214_v4.xlsx`, 681.811 Byte, SHA-256 `C68F9C67ED9581291910C51CB3BE74B9A5BF28336736350AEE439C07F500ADFB`.
- **Korrigiertes Ziel:** `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261217_v3.xlsx`, 680.801 Byte, SHA-256 `8EACB4A358BFB8CD139EE1E3E3862EFD13408AB74F7A7BF275533E1B5F2B9421`.
- Backup zum korrigierten Lauf: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze.backup_20261217_v2.xlsx`, SHA-256 `C68F9C67…` – bytegleich zur Quelle.
- Überholte Erstfassung: `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261217_v2.xlsx` (682.403 Byte, SHA-256 `7B3891FC…`), Backup `.backup_20261217.xlsx`.
- Snapshots: `data/artificial-analysis-free-snapshot-20261217.json` (801 Datensätze, 5 Seiten, Indexversion 5, Abruf `2026-12-17T16:46:34.765522+00:00`, SHA-256 `0b39330f9c2ead5deb9bd3a749f421528dc78166dd34436c8ed37f0e42ffba52`); `data/openrouter-models-snapshot-20261217.json` (181 Katalogmodelle, `max_price=2`, Abruf `2026-12-17T16:46:35.655575+00:00`, SHA-256 `061d9b18a52814e290aedab59bb6a8f7819cab83c047568a4c24ee48a3f356c4`).
- Review-Bericht korrigiert: `review/workbook_review_20261217_v3.json` (`review_version 1.2`, `verdict: conformant`, 0 Findings); der Erstbericht `review/workbook_review_20261217.json` gehört zu `_v2`.
- Kostenprofil unverändert: `explorer_total_costs_2026-06-30_2026-12-10.csv`, 70 Zeilen, `cost_total` 116,154197 USD.

## Laufzahlen (`_v3`)

- Artificial Analysis: 801 Datensätze, 189 ausgewählte AA-Varianten.
- OpenRouter: 181 Katalogmodelle, 181 Short-Context-Modelle mit numerischen Preisen.
- Vergleich: 328 Modellzeilen (A–W), 95 Zeilen mit beiden Werten (`matched_rows`), 89 AA-Varianten mit Treffer (48 distinct OR-IDs), 93 Diagrammzeilen.
- Korrigierte Zuordnung: `DeepSeek V4.1 Flash 1214 (Max)` erscheint nur mit `deepseek/deepseek-v4.1-flash-1214` (Intelligenz 41; Input 0,034 / Output 0,46 / Cache 0,009); `DeepSeek V4.1 Flash 1017 (Max)` mit Intelligenz 32 und `DeepSeek V4 Pro 0813` mit 23/21/13 getrennt; die alten OR-Varianten `deepseek-v4.1-flash` (0910) und `deepseek-v4-pro` erscheinen als OR-only-Zeilen.
- Pareto bezahlt (`JA`, grün): GPT-6.2 Sol (Max) 57 bei 0,030691 USD, GPT-6.1 Terra (Max) 51 bei 0,015345 USD, Muse Ember 1.1 (Max) 41 bei 0,000865 USD, Tencent Hy4 Flash 24 bei 0,000486 USD.
- Free-Sieger (`JA (Free)`, hellblau): GLM-5.3 (Max) Intelligenz 32; `E4` bleibt 10. DeepSeek V4.1 Flash 1214 (41) liegt bei 0,001680 USD Task-Kosten und ist damit von Muse Ember 1.1 dominiert (nicht auf der Frontier).

## Qualitätsprüfung

- `_v3`: ZIP intakt (23 Einträge), 1.744 Formeln, 0 Fehlerzellen, 1 natives Chart; Review `conformant`, 0 Findings.
- Zwei durch den ersten Lauf aufgedeckte Review-Fehlalarme wurden behoben: `retrieval-missing` prüft nur bei vorhandener Quelle; `cost-magic-number` erkennt `*1000`/`G10*1000` nicht mehr als Faktor 10. Tests `tests/test_review_workbook.py` 23; Matching-Regressionstests in `tests/test_refresh_workbook.py`; Gesamtsuite 152 Tests grün.
- Visueller Render des korrigierten `_v3`: `review/render_20261217_v3/` (gitignored), PDF 142 A4-Seiten, 2.507.912 Byte, 142 PNGs; Schlüsselseiten 126 und 130 gesichtet: Diagramm zeigt Muse Ember 1.1 (Max), GLM-5.3 (Max) als oranger Free-Punkt, Tencent Hy4 Flash sowie rechts GPT-6.1 Terra (Max) und GPT-6.2 Sol (Max); gleiche Layoutbefunde wie `_v4` (Spaltenpaginierung, abgeschnittene Titel, Diagramm auf 126/130 zerteilt). Der Render des überholten `_v2` liegt unter `review/render_20261217_v2/`.
- Kein Commit/Push der Laufartefakte gemäß Wochenprompt; die Änderungen liegen zur Prüfung im Arbeitsbaum.

## Grenzen

- Kein Wrapper-/Windows-Aufgaben-Lauf (`Lauf-ID: manuell`, kein Record unter `review/monthly-runs/`).
- Der Korrektur-Lauf war `--offline` gegen die Live-Snapshots vom 17.12.; keine zweite API-Abfrage.
- Keine LibreOffice-Neuberechnung (`calculateAll()`) und kein Zellvergleich; geprüft wurden gespeicherte Formeln, Fehlertoken, ZIP, Struktur, Review und Render der Schlüsselseiten.
