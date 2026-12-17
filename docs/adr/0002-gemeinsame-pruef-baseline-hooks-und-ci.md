---
status: accepted
date: 2026-12-17
---

# Gemeinsame Prüf-Baseline für lokale Hooks und GitHub-CI

Die Prüfungen waren zwischen lokalem Hook, PowerShell-Adaptern und GitHub verstreut; Manifest-Hashes blockierten nur teilweise und die CI-Workflows fehlten. Nach der gemeinsamen Baseline aus `python-project-init` gelten dieselben Regeln lokal und in der CI: versionierte Hooks unter `.githooks/` mit `.local`-Adaptern, `test-gate.conf` (Ruff check/format, Pyright, Text-Hygiene, actionlint, pytest), gepinnte Werkzeuge in `requirements-ci.txt`, `pyproject.toml` für Ruff/pytest/Pyright und GitHub-Workflows `tests`, `actionlint`, `hook-regeln`, `permission-guard`, `dependency-review` sowie `zizmor`. Textdateien sind auf LF ohne BOM festgelegt; die Hook-Einstiege `pre-commit`, `commit-msg`, `pre-push` sind im Git-Index als `100755` geführt. Die SHA-256-Tabelle in `PROJECT_MANIFEST.md` blockiert in `pre-commit` (gegen den Git-Index via `--staged`) und in `pre-push`.

## Considered Options

- **Nur lokale Hooks:** schnell, aber nicht auf frischen Klonen und nicht in Pull Requests wirksam.
- **Nur CI:** schützt nicht vor fehlerhaften Commits und Secrets im lokalen Index.
- **Manifest weiter nur warnend:** lässt veraltete Prüfnachweise unbemerkt durch.

## Folgen

- CI-/Gate-Dateien müssen versioniert sein; ein frischer Klon braucht `pwsh`, `python`, `gitleaks` und (im Test-Gate) `actionlint`.
- Die Prüfungen laufen auf Ubuntu und Windows; `GITHOOKS_TEST_GATE=0` und `GITHOOKS_LOCAL_GATE=0` schalten in CI nur die lokalen Zusatzgates ab, nicht die Privacy-/Secret-Prüfung.
- Die Wochenläufe committen nicht mehr selbst; Änderungen bleiben zur Prüfung unversioniert.

## Nachtrag 17.12.2026

`PROJECT_MANIFEST.md` ist eine lokale, gitignorierte Projektakte (ADR 0005). Die SHA-256-Prüfung läuft lokal weiter in `pre-commit` und `pre-push`, aber nur, wenn die Datei vorhanden ist; in der CI und in frischen Klonen wird der Manifest-Schritt übersprungen.
