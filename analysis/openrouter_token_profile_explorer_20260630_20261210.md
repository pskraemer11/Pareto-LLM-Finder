# OpenRouter-Tokenprofil aus den Explorer-Aggregaten

Kostenquelle: `explorer_total_costs_2026-06-30_2026-12-10.csv`  
Erstellt: `2026-12-11T15:14:49.072912+01:00`  
Monats-Buckets: `2026-07-01` bis `2026-12-01`  
Aggregatschluessel (explorer_requests): **70**, Monate: **6**, Modelle: **46**

Quellen (nur Dateinamen): `explorer_tokens_prompt_2026-06-30_2026-12-10.csv`, `explorer_cached_tokens_2026-06-30_2026-12-10.csv`, `explorer_tokens_completion_2026-06-30_2026-12-10.csv`, `explorer_reasoning_tokens_2026-06-30_2026-12-10.csv`, `explorer_total_costs_2026-06-30_2026-12-10.csv`

## Gesamtsummen

- Prompt gesamt: **5.524.442.747**
- Cached gesamt: **5.283.287.597**
- Completion (Output) gesamt: **18.516.222**
- Reasoning gesamt: **9.630.765**
- Uncached gesamt: **241.155.150**
- Kosten gesamt: **$116,154197**

## Kohorten

| Profil | Requests | Uncached | Cache | Output | Kosten (USD) | Cache / Uncached | Output / Uncached | Request-Anteil (task_share) | Kostenanteil |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ohne Cache | 445 | 458.859 | 0 | 6.065 | 0,142620 | 0,0000 | 0,0132 | 1,19 % | 0,15 % |
| Mit Cache | 36954 | 222.264.900 | 5.217.695.398 | 18.052.700 | 95,431520 | 23,4751 | 0,0812 | 98,81 % | 99,85 % |

## Methode (request-gewichtet)

- Request-Zahlen: OpenRouter-Analytics-API (`request_count` je Monat/Modell/Variante, Granularitaet Monat).
- Join auf Explorer-Schluessel ueber den OpenRouter-Katalog (Anzeigename; ohne Katalog Fallback per Normalisierung): **46** von **70** API-Zeilen zugeordnet (**37399** Requests).
- Coverage: Requests **94,32 %**, Explorer-Prompt-Tokens **98,48 %** (Basis prompt tokens der gematchten Schluessel); Explorer-Schluessel ohne Requests: **24**.
- Katalogquelle: `openrouter-models-snapshot-20261211.json`. Variantenzuordnung: API-Variante free -> Explorer-Variante 'free' (bei Katalog-ID mit ':free'-Suffix bevorzugt), API-Variante standard -> 'standard'. Fehlt der primaere Variantenschluessel fuer Monat/Modell, wird ersatzweise die andere Explorer-Variante (standard/free) versucht; primaere Treffer haben Vorrang. Der Explorer-Bestand fuehrt ueberwiegend 'standard', daher kann freie API-Last auf 'standard'-Schluessel fallen.
- Durchschnittliche Tokens je Request sind die tatsaechlichen Kohortenmittel der gematchten Aggregate (keine uebernommenen Standard-Aufgabengroessen).

Gesamt: Cache/Uncached **21,9083**, Output/Uncached **0,0768**.

`task_share` ist der echte Request-Anteil der zugeordneten Analytics-Requests (Coverage: 94,32 %); zugeordnete Requests gesamt: **37399**.

## Durchschnittliche Tokens je Request

Die durchschnittlichen Tokens je Aufgabe sind die tatsaechlichen Mittel je Request der gematchten Explorer-Aggregate (Kohorten-Token-Summen / Kohorten-Requests), `derived from joined explorer requests`.

| Profil | Uncached je Aufgabe | Cache je Aufgabe | Output je Aufgabe | Ist-Kosten je Request (USD) |
|---|---:|---:|---:|---:|
| Ohne Cache | 1.031,1 | 0,0 | 13,6 | 0,000320 |
| Mit Cache | 6.014,6 | 141.194,3 | 488,5 | 0,002582 |

Gewichtete durchschnittliche Tokens je Standard-Aufgabe: Uncached **5.955,3**, Cache **139.514,3**, Output **482,9** (anteilsgewichtet mit task_share).

## Abgleich mit dem angegebenen Kontenverbrauch

- Kosten aus dem Explorer-Log: **$116,154197**
- Angegebener Kontenverbrauch (--billing-total): **$116,00**
- Differenz Log minus Konto: **$0,154197**
- Status (Toleranz 1 USD): **`match_within_1usd_of_user_reported_total`**
- Monats-Buckets: **2026-07-01 bis 2026-12-01**
- Der Explorer-Export (`explorer_total_costs_2026-06-30_2026-12-10.csv`) nennt den Zeitraum 2026-06-30 bis 2026-12-10. Die Zeilen sind Monats-Buckets (date__month, jeweils Monatserster); log_start_date/log_end_date sind daher die Bucket-Anfaenge 2026-07-01 bis 2026-12-01, keine tagesgenauen Grenzen. Die beobachtete Log-Summe wird mit dem vom Nutzer angegebenen Kontenverbrauch verglichen; Toleranz 1 USD.

## Datenqualitaet

- Schluessel je Datei: `{"cached": 69, "completion": 69, "cost": 70, "prompt": 69, "reasoning": 69}`
- Fehlende Schluessel je Datei (gegenueber dem Union-Join): `{"cached": 1, "completion": 1, "cost": 0, "prompt": 1, "reasoning": 1}`
- Parse-Fehler (Metrikwerte, als 0 gezaehlt): **0**
- Schluessel mit negativem uncached (auf 0 geklemmt): **0**
- Monate: **6**, Modelle: **46**
- Requests-API-Zeilen: **70**, zugeordnet: **46**, unmatched: **24**
- Requests zugeordnet/unzugeordnet/gesamt: **37399** / **2251** / **39650**
- Explorer-Schluessel ohne Requests: **24**; Token-Coverage (Prompt): **98,48 %**; Request-Coverage: **94,32 %**
- Gematchte Kosten: **$95,574140** von **$116,154197** (alle Explorer-Schluessel)

## Methodengrenzen

- Join-Coverage unter 100 % laesst unvermatchte API-Requests/Explorer-Schluessel in den Kohorten aus (siehe Datenqualitaet).
- `task_share` ist der Request-Anteil der zugeordneten Requests.
- Kohorten auf Aggregatebene (Monat x Modell x Variante): `cached == 0` gegen `cached > 0`, nicht je Request.
- Keine Cache-Kostenaufspaltung im Explorer; das Cache-Adjustment bleibt null und ist kein positiver Cachepreis.
- Monats-Buckets beginnen jeweils am Monatsersten; der Exportzeitraum steht im Dateinamen der Kosten-CSV.
