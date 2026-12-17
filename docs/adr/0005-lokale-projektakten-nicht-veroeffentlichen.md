---
status: accepted
date: 2026-12-17
---

# Lokale Projektakten bleiben außerhalb des öffentlichen Repositories

`MEMORIES.md`, `PLANUNG.md` und `PROJECT_MANIFEST.md` sind Arbeits- und Gedächtnisdateien des lokalen Projekts. Sie enthalten Sitzungsprotokolle, Planungsstände und den lokalen SHA-256-Prüfnachweis; für fremde Leser sind sie interne Arbeitsakte. Die dauerhaften Entscheidungen stehen öffentlich in `docs/adr/`, die Änderungen in `CHANGELOG.md`, der Betrieb in `README*` und `METHODOLOGY*`.

## Umsetzung

- Alle drei Dateien stehen root-bezogen in `.gitignore`, wurden aus dem Git-Index entfernt und per `git filter-repo` aus allen Commits entfernt; die lokalen Dateien bleiben im Arbeitsordner erhalten.
- `PROJECT_MANIFEST.md` ist damit keine Voraussetzung für CI und frische Klone: Der Manifest-Schritt in `.github/workflows/tests.yml` läuft nur, wenn die Datei vorhanden ist; `pre_commit.ps1` und `pre_push.ps1` prüfen die Tabelle nur bei vorhandener lokaler Datei. Lokal bleibt der Prüfnachweis aktiv.
- Verweise in README, METHODOLOGY, AGENTS, Skill und Policy auf die drei Dateien wurden als lokale, nicht versionierte Projektakten gekennzeichnet oder auf `CHANGELOG.md` und `docs/adr/` umgestellt.

## Folgen

- Ein frischer Klon enthält weder Planungsstand noch Sitzungsprotokoll noch Hash-Tabelle; die öffentliche Dokumentation stützt sich auf `README*`, `METHODOLOGY*`, `CHANGELOG.md` und `docs/adr/`.
- Die Historie wurde erneut bereinigt; alle Commit-Hashes ändern sich (wie bei ADR 0004). Ein Git-Bundle der Vorfassung liegt gitignored unter `backups/`.
- `tools/check_manifest_hashes.py` und `tests/test_manifest_hashes.py` bleiben für die lokale Prüfung erhalten; in der öffentlichen CI wird der Manifest-Schritt übersprungen.

## Verworfene Alternativen

- Alle drei Dateien veröffentlichen: widerspricht der Trennung von interner Arbeitsakte und öffentlicher Dokumentation.
- Nur aus dem Index entfernen, nicht aus der Historie: alte Fassungen blieben öffentlich einsehbar.
- Manifest weiter in der CI prüfen: in einem frischen Klon fehlt die Datei; der Pflicht-Check `tests` würde fehlschlagen.
