# OpenRouter-Tokenprofil

Quelle: `openrouter_activity_2026-10-13.csv`  
Erstellt: `2026-10-13T17:42:25.000575+02:00`  
Zeitraum: `2026-09-20 11:47:03.371000` bis `2026-10-12 16:23:48.473000`  
Zeilen: **585**, Modelle: **11**, Provider: **7**, aktive Tage: **7**

## Abgrenzung

Die Primärrelation verwendet nur nicht abgebrochene Zeilen mit vollständigen, nichtnegativen Tokenfeldern und den Abschlussgründen `complete`, `stop` oder `tool_calls`. `length`-Zeilen werden für die robuste Hauptrelation ausgeschlossen, aber in der Datenqualitätsübersicht behalten.

`tokens_prompt` wird als gemeldetes Promptvolumen behandelt. Das abgeleitete nicht gecachte Inputvolumen ist `tokens_prompt - tokens_cached`. `tokens_cached` wird separat geführt und nicht ein zweites Mal zum Prompt addiert. `tokens_completion` wird als gemeldetes Outputvolumen verwendet; `tokens_reasoning` wird separat berichtet und nicht erneut addiert. Die OpenRouter-Dokumentation beschreibt Reasoning-Tokens als Bestandteil der Completion-Tokens; im vorliegenden Export gibt es jedoch Zeilen mit mehr Reasoning- als Completion-Tokens. Daher wird die Spalte nicht addiert, sondern als Datenqualitätsindikator ausgewiesen: https://openrouter.ai/docs/api/api-reference/generations/get-generation

## Datenqualität

- Abgebrochene Zeilen: **0**
- Zeilen ohne vollständige verwertbare Tokenfelder: **0**
- Aus der Primärrelation ausgeschlossen: **3**
- Abschlussgründe: `{"stop": 424, "length": 1, "tool_calls": 158, "<missing>": 2}`
- Zeilen mit Reasoning-Tokens: **140**; Zeilen mit `tokens_reasoning > tokens_completion`: **1**

## Aggregierte Tokenrelation

| Kohorte | Uncached Input | Cache | Output | Cache / Input | Output / Input | Input-Anteil | Cache-Anteil | Output-Anteil |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Alle gültigen Tokenzeilen | 6.439.435 | 13.615.903 | 154.388 | 2,114 | 0,024 | 31,86 % | 67,37 % | 0,76 % |
| Primärkohorte | 6.438.562 | 13.489.951 | 146.388 | 2,095 | 0,023 | 32,07 % | 67,20 % | 0,73 % |

## Robuste Zeilenverteilungen der Primärkohorte

| Verhältnis | Median | P25 | P75 |
|---|---:|---:|---:|
| Cache-Anteil am Prompt | 0,000 | 0,000 | 0,000 |
| Cache / Uncached Input | 0,000 | 0,000 | 0,000 |
| Output / Uncached Input | 0,004 | 0,002 | 0,017 |
| Output / Prompt | 0,002 | 0,002 | 0,004 |

## Cache-aktive Primärkohorte

Von **582** Primärzeilen haben **143** mindestens einen Cache-Token. In dieser Teilmenge beträgt das aggregierte Verhältnis Cache/Uncached-Input **17,307** und Output/Uncached-Input **0,155**.

## Kostenabgleich mit OpenRouter

Die beiden Profile werden nach Aufgabenzeilen gewichtet, nicht nach dem Median einzelner Tokenverhältnisse. Das ist eine separate Reconciliation gegen den im Export enthaltenen Ist-Kostenwert `cost_total`.

| Profil | Zeilen | Aufgabenanteil | Kostenanteil | Input je Aufgabe | Cache je Aufgabe | Output je Aufgabe | Ist-Kosten je Aufgabe | signiertes Cache-Adjustment |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ohne Cache | 439 | 75,43 % | 63,05 % | 12.891,0 | 0,0 | 57,7 | $0,010046 | $0,006715 gesamt |
| Mit Cache | 143 | 24,57 % | 36,95 % | 5.450,6 | 94.335,3 | 846,5 | $0,018074 | $-14,325894 gesamt |

Gewichtete Ist-Kosten je Aufgabe: **$0,012019**. Die Rekonstruktion aus den beiden Profilen ergibt **$0,012019**; Residuum: **$0,000000000000**.
Ist-Kosten Primärkohorte gesamt: **$6,994793**. `cost_cache` wird als signiertes Kosten-Adjustment behandelt, nicht als positiver Cachepreis; das aggregierte Adjustment beträgt **$-14,319179**.

## Abgleich mit dem Kontenverbrauch

Für die Abrechnung wird die vollständige gültige Tokenmenge verwendet, also einschließlich technisch abgeschlossener oder `length`-begrenzter Zeilen, die aus der Primärrelation ausgeschlossen sind, aber Kosten verursachen können.

- `cost_total` aus dem vollständigen Log: **$6,994793**
- Extern angegebener Kontenverbrauch: **$n/a**
- Differenz Log minus Konto: **$n/a**
- Ergebnis bei Toleranz von 0,01 USD: **`not_run`**
- Logabdeckung: **2026-09-20 bis 2026-10-12**; Referenzzeitraum: **None bis None**; vollständig abgedeckt: **True**

## Interpretation für die Kostenformel

Die Logdaten liefern zwei empirische Aufgabenprofile. Für eine konkrete Modell-/Providerpreiszeile wird jeweils gerechnet:

`Kosten je Aufgabe = (UncachedInput x Inputpreis + Cache x Cachepreis + Output x Outputpreis) / 1.000.000`

Für das Workbook müssen Input-, Cache- und Outputpreise des exakten Modells/Providers aus einem zeitlich passenden OpenRouter-Preissnapshot stammen. Der vorliegende Export validiert die Gewichtung gegen `cost_total`; er ersetzt keinen historischen Preis-Snapshot. Ein aktueller Katalog ohne exakte Modell-/Provider-ID darf nicht per Fuzzy-Match verwendet werden.

## Top-Modelle nach Primärvolumen

| Modell | Zeilen | Uncached Input | Cache | Output | Cache/Input | Output/Input |
|---|---:|---:|---:|---:|---:|---:|
| `google/gemini-3.8-flash-20260902` | 78 | 721.857 | 6.040.325 | 42.708 | 8,368 | 0,059 |
| `openai/gpt-5.6-luna-20260709` | 52 | 245.402 | 4.889.694 | 55.224 | 19,925 | 0,225 |
| `unbiased/pareto-20260917` | 38 | 1.555.204 | 2.353.992 | 30.489 | 1,514 | 0,020 |
| `google/gemini-3.5-flash-lite-20260721` | 399 | 2.884.255 | 4.020 | 7.658 | 0,001 | 0,003 |
| `cohere/north-mini-code-20260617` | 5 | 474.313 | 0 | 3.376 | 0,000 | 0,007 |
| `dots-studio/dots-3-note-preview-20260813` | 4 | 351.769 | 98.304 | 1.446 | 0,279 | 0,004 |
| `apodex/apodex-1.1-mini-20261001` | 2 | 129.833 | 103.616 | 3.146 | 0,798 | 0,024 |
| `deepseek/deepseek-v4.1-flash-20260910` | 1 | 48.072 | 0 | 237 | 0,000 | 0,005 |
| `openai/gpt-6-luna-20260922` | 1 | 25.864 | 0 | 1.893 | 0,000 | 0,073 |
| `google/gemini-3.1-pro-preview-20260219` | 1 | 969 | 0 | 183 | 0,000 | 0,189 |
| `openai/gpt-6.1-sol-20260929` | 1 | 1.024 | 0 | 28 | 0,000 | 0,027 |
