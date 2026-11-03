# Git Hooks

Das Repository nutzt versionierte Hooks ueber `core.hooksPath=.githooks`.

- `pre-commit`: blockierend sind Whitespace-Fehler, Geheimnis-Muster in den gestagten Texten
  und Ruff-Befunde. Die Abweichung der SHA-256-Tabelle im `PROJECT_MANIFEST.md` ist eine
  Warnung und blockiert nicht, damit der planmaessige Monatslauf nicht scheitert.
  Diagnoseausgaben geben niemals Trefferinhalte wieder.

Aktivierung in diesem Klon:

```powershell
git config core.hooksPath .githooks
```
