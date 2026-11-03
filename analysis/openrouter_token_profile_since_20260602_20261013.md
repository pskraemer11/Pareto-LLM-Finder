# OpenRouter-Tokenprofil

Quelle: `openrouter_activity_since_ 2nd_June_2026-10-13.csv`  
Erstellt: `2026-10-13T17:42:24.853673+02:00`  
Zeitraum: `2026-06-02 11:16:30.034000` bis `2026-10-12 16:23:48.473000`  
Zeilen: **988**, Modelle: **21**, Provider: **15**, aktive Tage: **16**

## Abgrenzung

Die Primärrelation verwendet nur nicht abgebrochene Zeilen mit vollständigen, nichtnegativen Tokenfeldern und den Abschlussgründen `complete`, `stop` oder `tool_calls`. `length`-Zeilen werden für die robuste Hauptrelation ausgeschlossen, aber in der Datenqualitätsübersicht behalten.

`tokens_prompt` wird als gemeldetes Promptvolumen behandelt. Das abgeleitete nicht gecachte Inputvolumen ist `tokens_prompt - tokens_cached`. `tokens_cached` wird separat geführt und nicht ein zweites Mal zum Prompt addiert. `tokens_completion` wird als gemeldetes Outputvolumen verwendet; `tokens_reasoning` wird separat berichtet und nicht erneut addiert. Die OpenRouter-Dokumentation beschreibt Reasoning-Tokens als Bestandteil der Completion-Tokens; im vorliegenden Export gibt es jedoch Zeilen mit mehr Reasoning- als Completion-Tokens. Daher wird die Spalte nicht addiert, sondern als Datenqualitätsindikator ausgewiesen: https://openrouter.ai/docs/api/api-reference/generations/get-generation

## Datenqualität

- Abgebrochene Zeilen: **0**
- Zeilen ohne vollständige verwertbare Tokenfelder: **0**
- Aus der Primärrelation ausgeschlossen: **8**
- Abschlussgründe: `{"stop": 732, "length": 6, "tool_calls": 248, "<missing>": 2}`
- Zeilen mit Reasoning-Tokens: **249**; Zeilen mit `tokens_reasoning > tokens_completion`: **2**

## Aggregierte Tokenrelation

| Kohorte | Uncached Input | Cache | Output | Cache / Input | Output / Input | Input-Anteil | Cache-Anteil | Output-Anteil |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Alle gültigen Tokenzeilen | 11.375.827 | 24.279.228 | 229.401 | 2,134 | 0,020 | 31,70 % | 67,66 % | 0,64 % |
| Primärkohorte | 11.374.046 | 24.152.700 | 221.225 | 2,123 | 0,019 | 31,82 % | 67,56 % | 0,62 % |

## Robuste Zeilenverteilungen der Primärkohorte

| Verhältnis | Median | P25 | P75 |
|---|---:|---:|---:|
| Cache-Anteil am Prompt | 0,000 | 0,000 | 0,000 |
| Cache / Uncached Input | 0,000 | 0,000 | 0,000 |
| Output / Uncached Input | 0,004 | 0,002 | 0,024 |
| Output / Prompt | 0,003 | 0,002 | 0,004 |

## Cache-aktive Primärkohorte

Von **980** Primärzeilen haben **241** mindestens einen Cache-Token. In dieser Teilmenge beträgt das aggregierte Verhältnis Cache/Uncached-Input **14,074** und Output/Uncached-Input **0,099**.

## Kostenabgleich mit OpenRouter

Die beiden Profile werden nach Aufgabenzeilen gewichtet, nicht nach dem Median einzelner Tokenverhältnisse. Das ist eine separate Reconciliation gegen den im Export enthaltenen Ist-Kostenwert `cost_total`.

| Profil | Zeilen | Aufgabenanteil | Kostenanteil | Input je Aufgabe | Cache je Aufgabe | Output je Aufgabe | Ist-Kosten je Aufgabe | signiertes Cache-Adjustment |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ohne Cache | 739 | 75,41 % | 71,73 % | 13.068,9 | 0,0 | 69,9 | $0,012407 | $0,811636 gesamt |
| Mit Cache | 241 | 24,59 % | 28,27 % | 7.120,9 | 100.218,7 | 703,5 | $0,014993 | $-19,411293 gesamt |

Gewichtete Ist-Kosten je Aufgabe: **$0,013043**. Die Rekonstruktion aus den beiden Profilen ergibt **$0,013043**; Residuum: **$0,000000000000**.
Ist-Kosten Primärkohorte gesamt: **$12,781912**. `cost_cache` wird als signiertes Kosten-Adjustment behandelt, nicht als positiver Cachepreis; das aggregierte Adjustment beträgt **$-18,599657**.

## Abgleich mit dem Kontenverbrauch

Für die Abrechnung wird die vollständige gültige Tokenmenge verwendet, also einschließlich technisch abgeschlossener oder `length`-begrenzter Zeilen, die aus der Primärrelation ausgeschlossen sind, aber Kosten verursachen können.

- `cost_total` aus dem vollständigen Log: **$12,782220**
- Extern angegebener Kontenverbrauch: **$12,78**
- Differenz Log minus Konto: **$0,002220**
- Ergebnis bei Toleranz von 0,01 USD: **`match_within_cent_tolerance_but_log_coverage_incomplete`**
- Logabdeckung: **2026-06-02 bis 2026-10-12**; Referenzzeitraum: **2026-06-02 bis 2026-10-13**; vollständig abgedeckt: **False**

## Interpretation für die Kostenformel

Die Logdaten liefern zwei empirische Aufgabenprofile. Für eine konkrete Modell-/Providerpreiszeile wird jeweils gerechnet:

`Kosten je Aufgabe = (UncachedInput x Inputpreis + Cache x Cachepreis + Output x Outputpreis) / 1.000.000`

Für das Workbook müssen Input-, Cache- und Outputpreise des exakten Modells/Providers aus einem zeitlich passenden OpenRouter-Preissnapshot stammen. Der vorliegende Export validiert die Gewichtung gegen `cost_total`; er ersetzt keinen historischen Preis-Snapshot. Ein aktueller Katalog ohne exakte Modell-/Provider-ID darf nicht per Fuzzy-Match verwendet werden.

## Top-Modelle nach Primärvolumen

| Modell | Zeilen | Uncached Input | Cache | Output | Cache/Input | Output/Input |
|---|---:|---:|---:|---:|---:|---:|
| `deepseek/deepseek-v4-flash-20260423` | 36 | 847.928 | 7.283.200 | 25.387 | 8,589 | 0,030 |
| `google/gemini-3.8-flash-20260902` | 78 | 721.857 | 6.040.325 | 42.708 | 8,368 | 0,059 |
| `openai/gpt-5.6-luna-20260709` | 52 | 245.402 | 4.889.694 | 55.224 | 19,925 | 0,225 |
| `google/gemini-3.5-flash-lite-20260721` | 659 | 4.503.757 | 4.020 | 12.568 | 0,001 | 0,003 |
| `unbiased/pareto-20260917` | 38 | 1.555.204 | 2.353.992 | 30.489 | 1,514 | 0,020 |
| `openai/gpt-5.6-terra-20260709` | 34 | 1.689.906 | 2.232.922 | 15.377 | 1,321 | 0,009 |
| `inclusionai/ling-3.0-flash-fin-20260827` | 3 | 215.916 | 416.540 | 6.591 | 1,929 | 0,031 |
| `z-ai/glm-5.3-flash-20260826` | 29 | 85.471 | 484.352 | 10.195 | 5,667 | 0,119 |
| `google/gemini-3.7-flash-20260813` | 13 | 397.557 | 169.380 | 8.729 | 0,426 | 0,022 |
| `cohere/north-mini-code-20260617` | 5 | 474.313 | 0 | 3.376 | 0,000 | 0,007 |
| `dots-studio/dots-3-note-preview-20260813` | 4 | 351.769 | 98.304 | 1.446 | 0,279 | 0,004 |
| `apodex/apodex-1.1-mini-20261001` | 2 | 129.833 | 103.616 | 3.146 | 0,798 | 0,024 |
| `inclusionai/ling-3.0-flash-20260723` | 18 | 38.607 | 76.355 | 1.066 | 1,978 | 0,028 |
| `deepseek/deepseek-v4.1-flash-20260910` | 1 | 48.072 | 0 | 237 | 0,000 | 0,005 |
| `qwen/qwen3-235b-a22b-07-25` | 1 | 38.441 | 0 | 289 | 0,000 | 0,008 |
