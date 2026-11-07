# Git Hooks

Das Repository nutzt versionierte Hooks ueber `core.hooksPath=.githooks`.

- `pre-commit`: blockierend sind Whitespace-Fehler, Geheimnis-Muster in den gestagten Texten
  und Ruff-Befunde. Die Abweichung der SHA-256-Tabelle im `PROJECT_MANIFEST.md` ist eine
  Warnung und blockiert nicht, damit der planmaessige Monatslauf nicht scheitert.
  Diagnoseausgaben geben niemals Trefferinhalte wieder.
- `pre-push`: blockierend sind Ruff-Befunde und Python-Syntaxfehler in `automation/` und
  `tools/`. Die SHA-256-Tabelle ist auch hier nur eine Warnung. Die Pruefung ist
  repository-lokal und haengt nicht von der externen Automationsregistrierung ab.

Aktivierung in diesem Klon:

```powershell
git config core.hooksPath .githooks
```
