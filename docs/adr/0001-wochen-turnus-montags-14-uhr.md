---
status: accepted
date: 2026-12-17
---

# Wochen-Turnus montags 14:00 Uhr über die Windows-Aufgabenplanung

Der Preis- und Benchmark-Abgleich lief bisher monatlich am 1. um 14:00 Uhr über die Windows-Aufgabe `Monatlicher Benchmark-Abgleich (OpenCode)`. Weil OpenCode V2 keinen eigenen Cron besitzt und eine geschlossene Anwendung den Lauf verpasst, wird der Auslöser nicht in OpenCode verlagert. Der Ablauf wird stattdessen auf einen wöchentlichen Turnus montags 14:00 Uhr Ortszeit umgestellt; die bestehende Aufgabe wird über `automation/register_monthly_task.ps1` mit einem Wochen-Trigger (`TASK_TRIGGER_WEEKLY`, Montag) überschrieben, der Aufgabenname bleibt aus Kompatibilitätsgründen unverändert. `automation/start_monthly_run.ps1`, `automation/monthly-prompt.md`, `.opencode/commands/monthly-benchmark.md` und `tools/check_monthly_run_status.py` bewerten die Kalenderwoche (Montag–Sonntag) und den letzten fälligen Montag 14:00 Uhr.

## Folgen

- Die Betriebsumstellung bleibt beim Nutzer: `pwsh -NoProfile -File automation\register_monthly_task.ps1` muss einmal ausgeführt werden; danach ist der nächste vorgesehene Lauf der 21.12.2026.
- Ohne Wochen-Nachweis meldet der Statusprüfer `missing` bzw. bei unverifiziertem Eintrag `unknown`; frühere Wochen werden nicht rekonstruiert.
- Die Skriptnamen `monthly-*` und der Aufgabenname bleiben historisch benannt, obwohl der Turnus wöchentlich ist.
