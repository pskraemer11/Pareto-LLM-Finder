# Monatlicher Preis- und Benchmark-Abgleich

Führe den monatlichen Abgleich im kanonischen Projektordner aus. Alle Pfade sind relativ zum Projektordner; schreibe ausschließlich hier. Kein Push, kein Zugriff auf `Documents`.

## Vorbereitung

1. Lies `AGENTS.md`, `automation/memory.md` und den Skill `monthly-price-benchmark-workbook`. Dessen Datenregeln gelten unverändert.
2. Aktualisiere den Submodul-Zeiger: `git -c protocol.file.allow=always submodule update --remote external/benchmarks`.
3. Prüfe den aktuellen Stand mit `python automation/refresh_workbook.py --dry-run`. Die Ausgabe nennt Quellmappe, Zielmappe und Backup. Die Quellmappe wird nie überschrieben.
4. Aktualisiere die lokale Inventur mit `pwsh -NoProfile -File automation/list-models.ps1`. Die Quelle (`lms`, `api` oder `derived-from-filesystem`) gehort in den Laufbericht. Fehlt der Daemon, ist das eine Teilabdeckung kein Laufabbruch.

## Ausführung

5. Führe den Refresh aus: `python automation/refresh_workbook.py --run-date <JJJJ-MM-TT>`. Er erzeugt eine neue datierte Arbeitsmappe und ein bytegleiches Backup. Bei fehlenden Live-Quellen `--offline` verwenden und die verwendeten Snapshots im Bericht nennen. Der Kostenprofil-Report ist `analysis/openrouter_token_profile_explorer_20260630_20261210.json`; bei neuen Explorer-CSVs zuerst `python analysis/openrouter_explorer_profile.py` ausführen (Hilfe: `--help`).
6. Ergebnisse und Belege gehören nach `review/`, Snapshots nach `data/`. Bestehende datierte Fassungen bleiben erhalten.
7. Prüfe die erzeugte Mappe: Reopen, Blattnamen, Zelltypen, Formeln, Formel-Fehlertoken, ZIP-Integrität und das native Diagramm. Eine Sichtprüfung in LibreOffice ist Teil des Nachweises; ist sie nicht möglich, Grund und Status `qa_pending` nennen.

## Abschluss

8. Ergänze `automation/memory.md` um einen Laufeintrag mit Datum, Status (`SUCCESS`, `PARTIAL_SUCCESS`, `NO_UPDATE` oder `FAILED`), Quellen, Abdeckung, Fallbacks und offenen Punkten.
9. Ergänze `CHANGELOG.md` und aktualisiere `PROJECT_MANIFEST.md`, wenn sich Prüfnachweise geändert haben.
10. Führe `python -m ruff check .` und `python -m pytest -q` aus. Danach die geänderten Artefakte committen. Ein fehlgeschlagener Commit wird im Bericht genannt, beendet den Lauf aber nicht.

Keine API-Schlüssel, Tokens oder echten Nutzerpfade in Dateien, Logs, Berichte oder Commits schreiben.
