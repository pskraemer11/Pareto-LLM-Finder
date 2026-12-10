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

Zuerst pruefen die gemeinsamen Einstiege Secrets (gitleaks) und die
verbotenen E-Mail-Domains; danach laufen die lokalen PowerShell-Gates:

- `pre_commit.ps1`: blockierend sind Whitespace-Fehler, Geheimnis-Muster in den gestagten Texten
  und Ruff-Befunde. Die Abweichung der SHA-256-Tabelle im `PROJECT_MANIFEST.md` ist eine
  Warnung und blockiert nicht, damit der planmaessige Monatslauf nicht scheitert.
  Diagnoseausgaben geben niemals Trefferinhalte wieder.
- `pre_push.ps1`: blockierend sind Ruff-Befunde und Python-Syntaxfehler in `automation/` und
  `tools/`. Die SHA-256-Tabelle ist auch hier nur eine Warnung. Die Pruefung ist
  repository-lokal und haengt nicht von der externen Automationsregistrierung ab.

`GITHOOKS_TEST_GATE=0` schaltet nur das optionale Test-Gate ueber
`.githooks/test-gate.conf` ab (hier nicht vorhanden), nicht die `.local`-Adapter.

Aktivierung in diesem Klon:

```powershell
git config core.hooksPath .githooks
```
