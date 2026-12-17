---
status: accepted
date: 2026-12-17
---

# GitHub-Veröffentlichung: private Ordner entfernen, Historie bereinigen, Submodul ablösen

Das Projekt wird als öffentliches Repository `pskraemer11/Pareto-LLM-Finder` auf GitHub veröffentlicht. Vor dem ersten Push müssen private Daten und lokale Pfade aus Arbeitsbaum und Historie verschwinden:

- `data/` enthält Rechnungen, Nutzungs- und Kostenexporte sowie Kontodaten (privat) und wird als Ganzes gitignored und nicht mehr versioniert. Ein frischer Klon erzeugt Snapshots beim ersten Live-Lauf selbst; `--offline` braucht vorhandene lokale Snapshots.
- `backups/` enthält lokale Sicherungen, ältere Skill-Kopien und Historie-Bundles; es ist gitignored und nicht mehr versioniert.
- `external/benchmarks` ist ein lokaler Checkout ohne aktive Nutzung. Die Submodul-Einbindung (`.gitmodules`, Gitlink) wird entfernt; der lokale Ordner bleibt gitignored erhalten. Die aktive Identitäts- und Matching-Logik liegt in `automation/refresh_workbook.py` (bereits am 11.12.2026 entschieden, lokal dokumentiert in `PLANUNG.md` §8).
- Rohe Chat-Exporte unter `docs/Chat-Konsolidierung-2026-10-13/` und `docs/openrouter_billing_reference_20261013.md` wurden vor der Veröffentlichung entfernt.
- Die lokalen Projektakten `MEMORIES.md`, `PLANUNG.md` und `PROJECT_MANIFEST.md` werden nicht veröffentlicht (ADR 0005).
- Benutzerpfade in Textdateien und in den XML-Inhalten versionierter xlsx-Arbeitsmappen werden durch `$HOME` ersetzt. Betroffene alte xlsx-Fassungen werden aus der Historie entfernt und die 16 bereinigten aktuellen Fassungen neu aufgenommen. Die 5 `.lnk`-Verknüpfungen wurden gelöscht.
- Die beiden lokalen Tree-Refs `refs/codex/turn-diffs/checkpoints/...` (alte Blobs ohne Commit-Charakter) werden gelöscht.
- Lizenz: GPL-3.0 (`LICENSE`); `SECURITY.md` mit Verweis auf GitHubs Private Vulnerability Reporting. Das GitHub-Ruleset nutzt die vier Pflicht-Checks `tests`, `actionlint`, `hook-regeln` und `permission-guard` gemäß Skill `python-project-init`.

## Umsetzung

Die Historie wird mit `git filter-repo` bereinigt: Entfernen der Pfade `data/`, `backups/`, `external/benchmarks`, `.gitmodules`, der Chat-Exporte und der Abrechnungsreferenz aus allen Commits; Ersetzen der Benutzerpfade durch `$HOME` in Textdateien; Entfernen der betroffenen alten xlsx-Pfade aus der Historie und Neuaufnahme der 16 bereinigten aktuellen xlsx-Fassungen; anschließend werden Codex-Refs gelöscht und alte Objekte bereinigt. Vor der Bereinigung entsteht ein ignoriertes Git-Bundle unter `backups/`. Die Manifest-Hashes werden danach neu geschrieben.

## Folgen

- Alle Commit-Hashes ändern sich erneut. Verweise auf ältere Hashes in Doku und Changelog bleiben historische Bezeichner (wie bei ADR 0003).
- Die öffentliche Historie enthält keine Rechnungen, Nutzungsdaten, Chat-Exporte, lokalen Benutzerpfade und kein Submodul mehr.
- Das lokale Arbeitsverzeichnis behält `data/`, `backups/` und `external/benchmarks`; sie sind nur nicht mehr versioniert.
- Ein öffentlicher Klon hat keinen Vor-Ort-Snapshot; offline-Läufe funktionieren dort erst nach einem Live-Lauf oder mit eigens bereitgestellten Snapshots.

## Verworfene Alternativen

- Submodul mit einer GitHub-URL weiterführen: Das Benchmarks-Projekt ist privat und lokal verändert; der Refresh braucht es nicht.
- Historie auf einen Commit zusammenfassen: verliert die nachvollziehbare Entwicklung; die Pfad- und Inhaltsbereinigung per `filter-repo` reicht.
- Nur den aktuellen Stand bereinigen: würde Benutzerpfade und private Daten in älteren Commits veröffentlichen.
