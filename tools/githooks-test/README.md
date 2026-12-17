# pre-push Verhaltensproben

`testrun.sh` sammelt die Verhaltensproben fuer `.githooks/pre-push` in einem
Aufruf — ohne echten Push: die Werte-Zeile wird von Hand uebergeben, so wie
git sie beim Hochladen an den Hook schicken wuerde. Nur Lesen, der Git-Stand
bleibt unangetastet.

## Aufruf

Aus dem Projektordner (Git-bash):

```console
bash tools/githooks-test/testrun.sh
```

Hinweis: In PowerShell zeigt `bash` auf Windows auf die WSL-Shell
(System32), in der `gitleaks` und die Windows-Pfade nicht sichtbar sind;
dort scheitern die Proben 1 und 2 an "gitleaks nicht gefunden". Den Lauf mit
Git-Bash starten, etwa `C:\Program Files\Git\bin\bash.exe tools/githooks-test/testrun.sh`.

Hinweis: `testrun.sh` setzt `GITHOOKS_TEST_GATE=0` und
`GITHOOKS_LOCAL_GATE=0`. Der Harness prueft nur Privacy- und Secret-Regeln;
das projektlokale PowerShell-Gate (`.githooks/pre-push.local` ->
`pre_push.ps1`: Ruff, compileall, Manifest) wuerde sonst die Lese-Proben
brechen. Echte Pushes ohne die Variable fuehren es weiter aus.

## Proben

| Probe | Eingabe                                                             | Erwartung           |
| ----- | ------------------------------------------------------------------- | ------------------- |
| 1     | saubere Werte-Zeile (LF, wie echtes git push)                       | Durchgang, Abgang 0 |
| 2     | Werte-Zeile mit CR-Endrest (Windows-Pruefstrecke)                   | Durchgang, Abgang 0 |
| 3     | Fernwert unlesbar (Text statt 40-stelliger Hex-Revision)            | Sperre, Abgang 1    |
| 4     | Fernwert zu kurz (Hex-Folge unzureichend)                           | Sperre, Abgang 1    |
| 5     | gitleaks nicht auffindbar (GITLEAKS_BIN/LOCALAPPDATA/HOME auf Temp) | Sperre, Abgang 1    |

Hintergrund: vor dem Umbau vom 22.10.2026 lief der Hook unter
Windows-Pruefstrecken in einen stillen Leerlauf (0 Commits gescannt,
gruene Meldung) — siehe CHANGELOG-Sektion "git-hooks" vom 22.10.2026 und
MEMORIES-Block "Abend (3)".
