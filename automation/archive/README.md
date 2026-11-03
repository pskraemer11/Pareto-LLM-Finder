# Archiv: Einmal-Artefakte des Workbook-Refreshs vom 13.10.2026

Diese Dateien sind **Historie**, kein Bestandteil des monatlichen Laufs.

## Inhalt

| Datei | Herkunft | Zweck |
|---|---|---|
| `refresh_workbook_20261013.py` | 13.10.2026, am 03.11.2026 um den Key-Fallback ergaenzt | Einmal-Generator des Workbook-Refreshs vom 13.10.2026: holt Artificial Analysis, OpenRouter-Katalog und OpenCode-Zen-Preise, schreibt die Snapshots, baut Vergleichs-, Zen- und Pareto-Blaetter, ergaenzt die Intelligence-/Coding-Kosten-Grafik. |
| `refresh_workbook_20261013.before_axis_cache_fix_20261014.py` | 14.10.2026 | Vorzustand vor der Achsen-/Cache-Reparatur. |
| `refresh_workbook_20261013.before_openrouter_filter_20261014.py` | 14.10.2026 | Vorzustand vor der OpenRouter-Katalogfilterung. |
| `refresh_workbook_20261013.py.before_key_fallback_20261103.py` | 03.11.2026 | Vorzustand vor dem Key-Fallback (`OPENROUTER_MANAGEMENT_KEY` -> `OPENROUTER_API_KEY`). |
| `update_workbook_20261010.py` | 10.10.2026 | Einmal-Skript des Refreshs vom 10.10.2026: schrieb die OpenRouter-AA-Transportspalten in die Arbeitskopie `Preisvergleich OpenCode Go+Zen, Marktplätze_Arbeitskopie_20261010.xlsx`. Lag zuvor als Datei `automation/scripts` ohne Endung im aktiven Ordner. Es ist das einzige Artefakt, das den `OPENROUTER_MANAGEMENT_KEY` zwingend braucht, und laeuft nicht mehr (Eingabemappe existiert nicht). |

## Warum das nicht mehr der monatliche Runner ist

- Der **aktive Automations-Prompt**, der **Skill** `monthly-price-benchmark-workbook` und dessen `references/policy.md` verweisen ausschliesslich auf `analysis/openrouter_token_profile.py`. Auf die Skripte in diesem Ordner wird nicht verwiesen.
- Das Skript ist **nicht wiederholbar**: `WORKBOOK` zeigt auf `workbook/Preisvergleich OpenCode Go+Zen, Marktplätze.xlsx` (existiert nicht mehr), die Snapshot-Namen sind auf `*_20261013.json` festgeschrieben, und `main()` erwartet den Ergebnisbericht des Token-Profils. Ein erneuter Lauf wuerde zudem die historischen Snapshots ueberschreiben.
- Der Monatslauf ist **prompt-, policy- und skillgetrieben**: der Agent arbeitet die Regeln aus `automation/memory.md` (Abschnitte 2 bis 8) und dem Skill ab und erzeugt daraus eine neue datierte Arbeitskopie.

## Wo die verbindlichen Regeln stehen

- `~/.agents/skills/monthly-price-benchmark-workbook/SKILL.md` und `references/policy.md` (Ablauf, Gates, Quellen).
- `automation/memory.md` (Projekt-Policy inklusive Diagramm-, Cache-, Pareto- und Kostenregeln).
- `automation/apply_calc_xy_labels.py` (bleibt bewusst **nicht** in diesem Archiv: es setzt die operative Calc-F9-Diagrammplatzierung um).
- `CHANGELOG.md`, `COMPACTIONS.md`, `PROJECT_MANIFEST.md` (Nachweis der Arbeitsstaende).

## Pfadumleitung

Die Dateien lagen zuvor unter `automation/`. Historische Eintraege in `CHANGELOG.md`, `COMPACTIONS.md` und `automation/memory.md` nennen daher noch den alten Pfad; massgeblich ist seit dem 03.11.2026 `automation/archive/`.

## Loeschung

Die Dateien koennen auf ausdruecklichen Wunsch geloescht werden. Damit entfaellt die einzige ausfuehrbare Referenzimplementierung des Workbook-Aufbaus der Arbeitsmappe V22 bis V28; die Arbeitsmappen selbst, die Reviewberichte und die Regelbeschreibungen in `automation/memory.md` bleiben davon unberuehrt.
