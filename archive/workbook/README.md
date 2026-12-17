# Archiv überholter Workbook-Fassungen

Stand: 17.12.2026

Hier liegen die datierten Arbeitskopien, Backups und Chart-Belege, die vom Wochenlauf überholt oder durch eine manuelle LibreOffice-Speicherung ersetzt wurden. Nichts wurde gelöscht; die Dateien sind mit `git mv` bzw. `Move-Item` aus `workbook/` übernommen, damit die Historie erhalten bleibt.

Aktiv in `workbook/` bleiben die versionierten Fassungen der letzten Läufe:

- `Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261214_v4.xlsx` – neueste datierte Pipeline-Fassung (14.12.2026); `automation/refresh_workbook.py --dry-run` wählt sie als Quelle.
- `Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261214_v3.xlsx`, `.backup_20261214_v2.xlsx`, `.backup_20261214_v3.xlsx` – vorherige Fassungen und Backups desselben Laufs.
- die älteren versionierten Fassungen (`20261015_v28`, `20261210_v2`, `20261211_v2`, Backups 20261013/20261010/20261211) sowie der Chart-Beleg `Artificial Intelligence Index vs OpenRouter Costs 20261101.png`.

Am 17.12.2026 zusätzlich archiviert (untracked Zwischenstände bzw. manuelle Speicherung):

- `Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261214_v2.xlsx` – erster 14.12.-Lauf (überholte Zwischenfassung).
- `Preisvergleich OpenCode Go+Zen, Marktplätze.backup_20261214.xlsx` – Backup derselben Zwischenfassung.
- `Preisvergleich OpenCode Go+Zen, Marktplätze_aktualisiert_20261214_v4_2.xlsx` – LibreOffice-Speicherung vom 15.12.2026 (gleiche Daten/Formeln wie `_v4`, Chart-Hilfsspalten umgesetzt; kein Pipeline-Ergebnis).
- `Pareto AA Index vs task costs 20261213.png` – Chart-Beleg vom 13.12.2026.

Neue Läufe schreiben weiterhin nach `workbook/`. Die Dateien hier sind Nachweis und werden nicht vom Refresh verändert.
