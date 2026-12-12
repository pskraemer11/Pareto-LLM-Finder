# Kostenstatistik OpenRouter – Gesamtzeitraum 30.06.–10.12.2026

Stand: 11.12.2026. Quelle dieser Auswertung: die im Projekt `automatisierter Benchmark-Abgleich`
versionierten OpenRouter-Explorer-Exporte plus die per Analytics-API geladenen Request-Zahlen.
Dieselbe Datei liegt als Kopie im Repo `AI+IDE-Hints` unter `tools/pareto-llm-picker/docs/`.

## Quellen

| Datei                                                                  | Inhalt                                                                                    |
|------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| `data/OpenRouter/explorer_tokens_prompt_2026-06-30_2026-12-10.csv`     | Prompt-Tokens je Monat × Modell × Variante                                                |
| `data/OpenRouter/explorer_cached_tokens_2026-06-30_2026-12-10.csv`     | Cache-Read-Tokens                                                                         |
| `data/OpenRouter/explorer_tokens_completion_2026-06-30_2026-12-10.csv` | Completion-Tokens (Output)                                                                |
| `data/OpenRouter/explorer_reasoning_tokens_2026-06-30_2026-12-10.csv`  | Reasoning-Tokens (separat ausgewiesen)                                                    |
| `data/OpenRouter/explorer_tokens_total_2026-06-30_2026-12-10.csv`      | Gesamt-Tokens (nur Konsistenzprüfung)                                                     |
| `data/OpenRouter/explorer_total_costs_2026-06-30_2026-12-10.csv`       | Kosten in USD                                                                             |
| `data/openrouter-requests-20260630-20261210.csv`                       | Request-Zahlen aus `POST /api/v1/analytics/query` (`request_count`, Granularität `month`) |
| `analysis/openrouter_token_profile_explorer_20260630_20261210.json`    | Profilrechnung (Kohorten, Coverage)                                                       |

## Methodik

- **Körnung:** 
  Monat × Modell (Anzeigename) × Variante; 70 Schlüssel, 46 Modelle, Buckets 2026-07 bis 2026-12.
  Kopf- und Fußzeilen (leere Monat/Modell-Zeile) werden übersprungen, Duplikate summiert.
- **Kostenparsing:** 
  Die Kosten-CSV schreibt Dezimalkommas in einfachen Anführungszeichen (z. B. `'0,003618'`); 
  wegen des Kommas entstehen zwei CSV-Felder. Das Skript fügt die Felder mit Dezimalkomma 
  wieder zusammen (`analysis/openrouter_explorer_profile.py`: `parse_cost_parts`).
  Ein naiver Import ergäbe 0 oder Vielfache – die Gesamtsumme wurde gegen den Kontenwert geprüft.
- **Definitionen:** 
  Uncached Input = Prompt − Cache-Read. Cache wird separat geführt und nicht zum Prompt addiert. 
  Reasoning-Tokens werden separat berichtet und nicht zum Output addiert.
- **Requests:** 
  Abruf per Analytics-API mit Management-Key (Auflösung: Prozess-Env, sonst Windows-User-
  Registry HKCU, sonst Machine-Registry HKLM). REST-Feldname ist `time_range` (snake_case); 
  `timeRange` wird ignoriert und liefert nur den letzten Monat. 
  Die API liefert datierte Permaslug-Slugs; der Join auf die Explorer-Schlüssel erfolgt 
  über den OpenRouter-Katalog (ID/Canonical mit Datumsersetzung YYYYMMDD→MMDD, 
  dann Anzeigename, dann eindeutige Normalisierung).
  Coverage: 37.399 von 39.650 Requests (94.3 %) und 98,5 % der Prompt-Tokens zugeordnet;
  24 API-Zeilen blieben ohne Explorer-Schlüssel.
- **Kohorten:** 
  Aggregat-Schlüssel mit Cache-Read > 0 („mit Cache“) vs. = 0 („ohne Cache“).
  Das request-gewichtete Profil rechnet nur über Schlüssel mit zugeordneten Requests.
- **Abgleich:** 
  Explorer-Kostensumme 116,154197 USD gegen den vom Nutzer genannten (abgerundeten) Kontenverbrauch
  116,00 USD → Differenz vernachlässigbar (`match_within_1usd_of_user_reported_total`).

## Ergebnis Gesamtzeitraum

| Kennzahl                              | Wert          |
|---------------------------------------|---------------|
| **Prompt-Tokens gesamt (Input)**      | 5.524.442.747 |
| davon **Cache-Read**                  | 5.283.287.597 |
| Uncached Input (Prompt − Cache)       |   241.155.150 |
| **Completion-Tokens (Output)**        |    18.516.222 |
| Reasoning-Tokens (Teilmenge, separat) |     9.630.765 |
| TokensTotal-Datei (Kontrolle)         | 5.603.206.573 |
| Kosten gesamt (USD)                   |   116,154197  |
| Requests (Analytics-API)              |       39.650  |
| Kosten je Request (gesamt)            | 0,002929 USD  |
| Cache-Read-Anteil am Prompt           |      95.63 %  |
| Cache / Uncached Input                |      21.9083  |
| Output / Uncached Input               |       0.0768  |
| Completion (Output) / Prompt (Input)  | 3,35165 10^-6 |
| Reasoning / Completion                |      52.0 %   |

Auffällig: Die TokensTotal-Datei liegt 60.247.604 über Prompt + Completion;
der Großteil konzentriert sich auf zwei Schlüssel (DeepSeek V4.1 Flash, Dez. 2026, und das Free-Modell
Muse Ember 1.1, Dez. 2026). Für die Rechnung werden nur die Primärfelder Prompt/Cache/Completion verwendet.

## Monatswerte

| Monat   | Prompt        | Cached        | Uncached    | Completion | Reasoning | Kosten USD | Requests | USD/Request |
|---------|---------------|---------------|-------------|------------|-----------|------------|----------|-------------|
| 2026-07 |        38.441 |             0 |      38.441 |        289 |         0 |    0,00    |      1   |  0,003618   |
| 2026-08 |    14.449.629 |    10.178.397 |   4.271.232 |     60.307 |    26.364 |    5,58    |    266   |  0,020984   |
| 2026-09 |     7.433.976 |     5.378.642 |   2.055.334 |     72.244 |    18.508 |    0,79    |    351   |  0,002255   |
| 2026-10 | 1.003.485.108 |   956.693.050 |  46.792.058 |  3.587.746 | 2.160.684 |   28,37    |  6.714   |  0,004226   |
| 2026-11 | 3.588.196.745 | 3.457.332.924 | 130.863.821 | 11.076.452 | 5.586.438 |   66,56    | 23.692   |  0,002809   |
| 2026-12 |   910.838.848 |   853.704.584 |  57.134.264 |  3.719.184 | 1.838.771 |   14,84    |  8.626   |  0,001721   |

## Kohorten (alle Explorer-Schlüssel)

| Kohorte    | Schlüssel | Prompt        | Cached        | Uncached    | Completion | Kosten USD |
|------------|-----------|---------------|---------------|-------------|------------|------------|
| Ohne Cache |    26     |     3.919.089 |             0 |   3.919.089 |     20.418 |   2,385157 |
| Mit Cache  |    44     | 5.520.523.658 | 5.283.287.597 | 237.236.061 | 18.495.804 | 113,769040 |

Request-gewichtet (nur zugeordnete Schlüssel, Profil-JSON): ohne Cache 445 Requests
(Ø 1.031,1 uncached Tokens je Request), mit Cache 36.954 Requests
(Ø 6.014,6 uncached / 141.194,3 Cache / 488,5 Output je Request).
Die Cache-Kostenaufteilung („cost_cache“) ist in den Explorer-Exporten nicht enthalten und wird nicht geschätzt.

## Top 12 Modelle nach Kosten (Gesamtzeitraum summiert)

| Modell (Variante)                   | Prompt        | Cached        | Completion | Kosten USD |
|-------------------------------------|---------------|---------------|------------|------------|
| Claude Haiku 5.5 (standard)         |   329.120.548 |   312.937.636 | 1.482.649  |  26,56     |
| Kimi K3.1 Pro (standard)            |    79.012.603 |    73.044.608 |   130.830  |  17,14     |
| DeepSeek V4.1 Flash 1017 (standard) | 2.653.604.573 | 2.554.226.295 | 8.472.290  |  16,74     |
| Muse Ember (standard)               | 1.420.271.711 | 1.362.773.196 | 4.196.206  |  13,18     |
| GPT-5.6 Terra (standard)            |     9.511.186 |     7.204.185 |   101.874  |   8,43     |
| GPT-6 Luna (standard)               |   360.564.621 |   343.682.550 | 2.456.984  |   8,10     |
| Pareto (standard)                   |     3.909.196 |     2.353.992 |    30.489  |   4,71     |
| GLM 5.3 Flash (standard)            |   212.805.939 |   208.032.617 |   204.084  |   4,41     |
| GPT-6.2 Sol (standard)              |     8.043.796 |     7.224.344 |    61.953  |   3,39     |
| GPT-5.6 Luna (standard)             |    56.485.058 |    49.014.957 |   233.799  |   3,36     |
| GPT-6.1 Terra (standard)            |    20.813.679 |    19.394.031 |   135.264  |   2,44     |
| GLM 5.3 (standard)                  |    11.992.179 |    10.126.881 |    67.687  |   1,73     |

## Grenzen

- Aggregate statt Einzelrequests: Verteilungen innerhalb eines Monats/Modells sind nicht rekonstruierbar;
  Ø-Werte je Request setzen die Request-Zuordnung voraus (Coverage oben).
- Nicht zugeordnete API-Requests (24 Zeilen, 2.251 Requests) und Explorer-Schlüssel ohne Requests
  (24) gehen nur in die Gesamtsummen ein, nicht in die Kohorten-Durchschnitte.
- Kosten je Monat stammen aus der Explorer-Kosten-CSV; eine Nachberechnung aus Tokenpreisen
  (historische Preis-Snapshots je Variante) wurde nicht durchgeführt.

## Reproduktion

```powershell
python analysis\openrouter_explorer_profile.py --fetch-requests --requests-out data/openrouter-requests-20260630-20261210.csv --prompt data/OpenRouter/explorer_tokens_prompt_2026-06-30_2026-12-10.csv --cached data/OpenRouter/explorer_cached_tokens_2026-06-30_2026-12-10.csv --completion data/OpenRouter/explorer_tokens_completion_2026-06-30_2026-12-10.csv --reasoning data/OpenRouter/explorer_reasoning_tokens_2026-06-30_2026-12-10.csv --cost data/OpenRouter/explorer_total_costs_2026-06-30_2026-12-10.csv --json analysis/openrouter_token_profile_explorer_20260630_20261210.json --markdown analysis/openrouter_token_profile_explorer_20260630_20261210.md
python -m pytest -q
```
