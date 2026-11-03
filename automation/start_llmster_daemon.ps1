<#
.SYNOPSIS
  Startet den llmster-Daemon updatefest (Anmeldeaufgabe der Inventur).

.DESCRIPTION
  Die Aufgabe "LLMStudio Daemon (llmster)" startet diese Datei statt einer
  versionsgebundenen llmster.exe. Dadurch ueberlebt der Autostart jedes
  llmster-Update: Die installierte Version wird bei jedem Start neu gesucht
  (~/.lmstudio/llmster/<Version>/llmster.exe, hoechste Version gewinnt).

  Der Versionswechsel selbst bleibt Aufgabe der LM-Studio-Anwendung: Sie legt ein
  Update in ~/.lmstudio/llmster/bootstrap-staging ab, das beim naechsten Start
  der App angewendet wird. Dieses Skript wendet kein Update an - der Aufruf von
  `llmster bootstrap` wuerde die GUI-Anwendung starten und damit den headless
  Betrieb stoeren.

  Ablauf:
  1. Neueste installierte llmster-Version suchen (bootstrap-staging ist eine Buehne).
  2. Laeuft der Daemon bereits: fertig.
  3. Laeuft die LM-Studio-Anwendung: fertig - sie stellt den Daemon selbst bereit
     (Modellliste dann ueber die API auf Port 1234 mit LM_API_TOKEN).
  4. Sonst den Daemon starten und pruefen.

  Log: %LOCALAPPDATA%\OpenAI\Codex\llmster-daemon.log
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$logFile = Join-Path $env:LOCALAPPDATA 'OpenAI\Codex\llmster-daemon.log'

function Write-Log([string]$Message) {
    $line = '{0} {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Message
    try { Add-Content -LiteralPath $logFile -Value $line -Encoding UTF8 } catch { }
}

function Get-LatestLlmster {
    $root = Join-Path $HOME '.lmstudio\llmster'
    if (-not (Test-Path -LiteralPath $root)) { return $null }
    $candidates = @(Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -ne 'bootstrap-staging' -and $_.Name -match '^\d+\.\d+\.\d+' } |
        Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'llmster.exe') } |
        Sort-Object -Property @{ Expression = { ($_.Name -split '-')[0] -as [version] } } -Descending)
    if ($candidates.Count -eq 0) { return $null }
    return (Join-Path $candidates[0].FullName 'llmster.exe')
}

function Test-DaemonRunning {
    return (@(Get-Process -Name 'llmster' -ErrorAction SilentlyContinue).Count -gt 0)
}

function Test-GuiRunning {
    # Erkennt die LM-Studio-Anwendung ueber Name und Pfad (die Prozessgruppe
    # "LM Studio" laeuft aus mehreren Prozessen).
    $byName = @(Get-Process -Name 'LM Studio' -ErrorAction SilentlyContinue).Count -gt 0
    if ($byName) { return $true }
    return (@(Get-Process -ErrorAction SilentlyContinue | Where-Object {
                $_.Path -and $_.Path -like '*\Programs\LM Studio\*'
            }).Count -gt 0)
}

try {
    if (Test-DaemonRunning) {
        Write-Log 'Daemon laeuft bereits - nichts zu tun.'
        exit 0
    }
    if (Test-GuiRunning) {
        Write-Log 'LM-Studio-Anwendung laeuft - sie stellt den Daemon bereit; eigener Start entfaellt.'
        exit 0
    }

    $exe = Get-LatestLlmster
    if (-not $exe) {
        Write-Log 'FEHLER: keine installierte llmster-Version unter ~\.lmstudio\llmster gefunden.'
        exit 1
    }
    Write-Log ("starte Version: {0}" -f $exe)
    Start-Process -FilePath $exe -WindowStyle Hidden | Out-Null
    Start-Sleep -Seconds 6
    if (Test-DaemonRunning) {
        $version = (& $exe --version 2>&1 | Out-String).Trim()
        Write-Log ("Daemon gestartet, Version {0}" -f ($version -replace '\s+', ' '))
        exit 0
    }
    # Kein harter Fehler: Die LM-Studio-Anwendung kann inzwischen gestartet sein
        # und den Daemon selbst uebernehmen.
        Write-Log 'Hinweis: Daemon nicht gestartet (die LM-Studio-Anwendung uebernimmt ihn dann selbst).'
        exit 0
}
catch {
    Write-Log ("FEHLER: {0}" -f $_.Exception.Message)
    exit 1
}
