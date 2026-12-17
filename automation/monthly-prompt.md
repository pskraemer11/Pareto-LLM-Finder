# Wöchentlicher Preis- und Benchmark-Abgleich

Führe den wöchentlichen Abgleich im kanonischen Projektordner aus. Alle Pfade sind relativ zum Projektordner; schreibe ausschließlich hier. Kein Push, kein Zugriff auf `Documents`. Die lokale LM-Studio-Inventur (`automation/list-models.ps1`) ist ein getrennter manueller Schritt und nicht Teil dieses Laufs; der Refresh liest ihre Dateien nicht und lässt den lokalen Bereich `not updated`.

## Vorbereitung

1. Lies `AGENTS.md`, `automation/memory.md` und den Skill `monthly-price-benchmark-workbook`. Dessen Datenregeln gelten unverändert.
2. Prüfe den aktuellen Stand mit `python automation/refresh_workbook.py --dry-run`. Die Ausgabe nennt Quellmappe, Zielmappe und Backup. Die Quellmappe wird nie überschrieben.

## Ausführung

3. Führe den Refresh aus: `python automation/refresh_workbook.py --run-date <JJJJ-MM-TT>`. Er erzeugt eine neue datierte Arbeitsmappe und ein bytegleiches Backup. Bei fehlenden Live-Quellen `--offline` verwenden und die verwendeten Snapshots im Bericht nennen. Der Kostenprofil-Report ist `analysis/openrouter_token_profile_explorer_20260630_20261210.json`; bei neuen Explorer-CSVs zuerst `python analysis/openrouter_explorer_profile.py` ausführen (Hilfe: `--help`).
4. Ergebnisse und Belege gehören nach `review/`, Snapshots nach `data/`. Bestehende datierte Fassungen bleiben erhalten.
5. Prüfe die erzeugte Mappe: Reopen, Blattnamen, Zelltypen, Formeln, Formel-Fehlertoken, ZIP-Integrität und das native Diagramm. Führe den deterministischen Review aus: `python skills\monthly-price-benchmark-workbook\scripts\review_workbook.py --workbook <Zielmappe> --report review\workbook_review_<Datum>.json`; nenne Verdikt und Befunde im Laufbericht. Eine Sichtprüfung in LibreOffice ist Teil des Nachweises; ist sie nicht möglich, Grund und Status `qa_pending` nennen.

## Abschluss

6. Ergänze `automation/memory.md` um einen Laufeintrag. Die Überschrift nennt Laufdatum und Uhrzeit (`## Workbook-Refresh JJJJ-MM-TT HH:MM Europe/Berlin`); der Eintrag beginnt mit `- Lauf-ID: <Lauf-ID>` (Lauf-ID aus der ersten Zeile des Auftrags; bei manuellem Lauf `manuell`) und `- Status: <SUCCESS|PARTIAL_SUCCESS|NO_UPDATE|FAILED>`, gefolgt von Datum, Quellen, Abdeckung, Fallbacks und offenen Punkten.
7. Ergänze `CHANGELOG.md` und aktualisiere die lokale, nicht versionierte `PROJECT_MANIFEST.md`, wenn sich Prüfnachweise geändert haben und die Datei vorhanden ist.
8. Führe `python -m ruff check .`, `python -m ruff format --check .`, `python -m pyright`, `python -m pytest -q`, `python scripts/check_text_hygiene.py` und `python tools/check_manifest_hashes.py` aus (Manifest bei geänderten Prüfnachweisen vorher mit `--update` aktualisieren; ohne lokale Datei wird der Manifest-Schritt übersprungen). Keinen Commit und keinen Push ausführen; die Änderungen bleiben für die Prüfung durch den Nutzer unversioniert. Eine fehlgeschlagene Prüfung wird im Bericht genannt, beendet den Lauf aber nicht.

Keine API-Schlüssel, Tokens oder echten Nutzerpfade in Dateien, Logs, Berichte oder Commits schreiben.
