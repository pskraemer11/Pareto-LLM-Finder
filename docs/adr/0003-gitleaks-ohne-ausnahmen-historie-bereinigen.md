---
status: accepted
date: 2026-12-17
---

# gitleaks bleibt aktiv; keine Secret-Ausnahmen in der Historie

Der Secret-Scan mit gitleaks (lokal in `pre-push` fail-closed, in CI mit gepinnter Version) fand in der Historie einen Fehlalarm: eine Prosa-Zeile in `backups/global-skills/2026-10-15/monthly-price-benchmark-workbook.SKILL.md` (Commit `f28d36c`, Zeile 67) wurde als `generic-api-key` erkannt. Dieser Eintrag war zuvor über `.gitleaksignore` unterdrückt. Da das Repository demnächst öffentlich auf GitHub veröffentlicht wird, soll gitleaks vollständig aktiv bleiben und keine Ausnahmenliste mitführen. Deshalb wird `.gitleaksignore` entfernt und die lokale Historie vor dem ersten Push einmalig mit `git filter-repo` bereinigt (die auslösende Phrase in der Backup-Datei wird in allen Commits entschärft).

## Folgen

- Historische Commit-Hashes vor der Bereinigung sind nach dem Rewrite nicht mehr auflösbar; Verweise in alten Doku-Einträgen sind historische Bezeichner. Ein Git-Bundle-Backup der alten Historie bleibt als ignoriertes, nicht versioniertes Bundle unter `backups/` als Sicherung erhalten.
- Künftige gitleaks-Fehlalarme werden an der Textstelle bereinigt oder die betroffene Datei wird entfernt, nicht per `.gitleaksignore` unterdrückt.
- Der erste öffentliche Push darf nur nach einem vollständigen gitleaks-Scan über die bereinigte Historie erfolgen.
- Eine zweite Bereinigung derselben lokalen Historie am 17.12.2026 vor der Veröffentlichung (Benutzerpfade, private Ordner, Submodul) ist in [0004-github-veroeffentlichung-bereinigung-und-submodul.md](0004-github-veroeffentlichung-bereinigung-und-submodul.md) festgehalten.
