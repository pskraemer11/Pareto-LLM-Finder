# Git Hooks

Das Repository nutzt versionierte Hooks ueber `core.hooksPath=.githooks`.

Die Einstiege `pre-commit`, `commit-msg` und `pre-push` sind byte-identische
Kopien der Vorlage `~/.agents/references/githooks/` und werden hier nicht
bearbeitet. Die Projektregeln haengen als `.local`-Adapter daneben:

| Datei              | Zweck                                                                                                     |
|--------------------|-----------------------------------------------------------------------------------------------------------|
| `pre-commit.local` | startet `pre_commit.ps1`; wird von `pre-commit` gesourct, damit der Test-Gate-Abschnitt erhalten bleibt   |
| `pre-push.local`   | startet `pre_push.ps1` und reicht die Ref-Update-Zeilen aus stdin unveraendert weiter                     |
| `commit-msg`       | nur die gemeinsame Nachrichten- und Identitaetspruefung; dieses Projekt hat kein eigenes `commit_msg.ps1` |

Die Einstiege `pre-commit`, `commit-msg` und `pre-push` muessen im Git-Index
ausfuehrbar sein (Modus `100755`); Git auf Linux/Linux-Runnern ueberspringt
sonst den Hook. `tests/test_hook_modes.py` prueft die Modi im Index.

Zuerst pruefen die gemeinsamen Einstiege Secrets (gitleaks) und die
verbotenen E-Mail-Domains; danach laufen die lokalen PowerShell-Gates:

- `pre_commit.ps1`: blockierend sind Whitespace-Fehler, Geheimnis-Muster in den gestagten
  Git-Index-Blobs (nicht im Arbeitsbaum), Ruff-Befunde und - falls die lokale,
  nicht versionierte Datei `PROJECT_MANIFEST.md` vorhanden ist - die Abweichung
  ihrer SHA-256-Tabelle (`python tools/check_manifest_hashes.py`). In einem
  frischen Klon ohne Manifest wird der Nachweis uebersprungen. Diagnoseausgaben
  geben niemals Trefferinhalte wieder.
- `pre_push.ps1`: blockierend sind Ruff-Befunde, Python-Syntaxfehler in `automation/` und
  `tools/` und - falls lokal vorhanden - die Abweichung der SHA-256-Tabelle im
  `PROJECT_MANIFEST.md`. Die Pruefung ist
  repository-lokal und haengt nicht von der externen Automationsregistrierung ab.

gitleaks laeuft ohne Ausnahmenliste (`.gitleaksignore` existiert nicht mehr).
Der fruehere Fehlalarm in einer Prosa-Zeile unter
`backups/global-skills/2026-10-15/` wurde am 17.12.2026 in der lokalen Historie
entschaerft (siehe `docs/adr/0003-gitleaks-ohne-ausnahmen-historie-bereinigen.md`);
Commit-Hashes von vor der Bereinigung sind nicht mehr aufloesbar.

Das Test-Gate ueber `.githooks/test-gate.conf` ist vorhanden: es laeuft bei
Aenderungen unter den dort konfigurierten `prefixes` und prueft mit `lint`
(ruff check, ruff format --check, pyright, `scripts/check_text_hygiene.py`,
actionlint) und `test` (pytest -q).

`GITHOOKS_TEST_GATE=0` schaltet nur das gemeinsame Test-Gate ueber
`.githooks/test-gate.conf` ab, nicht die `.local`-Adapter.
`GITHOOKS_LOCAL_GATE=0` schaltet nur das projektlokale PowerShell-Gate ab
(CI `.github/workflows/hook-regeln.yml` und `tools/githooks-test/testrun.sh`);
echte Pushes ohne die Variable fuehren es weiter aus.

Aktivierung in diesem Klon:

```powershell
scripts/enable-hooks.ps1
# oder:
git config core.hooksPath .githooks
```
