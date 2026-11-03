<#
.SYNOPSIS
  Startet die Codex-Desktop-App fuer den planmaessigen Monatslauf (Variante B).

.DESCRIPTION
  Wird per Windows-Aufgabenplanung bei der Anmeldung aufgerufen. Die Aufgabe
  loest den planmaessigen Cron-Lauf der Automation aus, der sonst nur laeuft,
  wenn die App zu diesem Zeitpunkt bereits offen ist.

  Der Aufruf ist absichtlich idempotent: Ist die App bereits aktiv, wird sie
  nur in den Vordergrund geholt. Pfade werden dynamisch ermittelt, damit die
  Aufgabe ein Update der App ueberlebt.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$logFile = Join-Path $env:LOCALAPPDATA 'OpenAI\Codex\automation-autostart.log'
function Write-Log {
    param([string]$Message)
    $line = '{0} {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Message
    try { Add-Content -LiteralPath $logFile -Value $line -Encoding UTF8 } catch { }
}

try {
    $codex = Get-ChildItem -Path (Join-Path $env:LOCALAPPDATA 'OpenAI\Codex\bin') -Directory -ErrorAction SilentlyContinue |
        Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'codex.exe') } |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1

    if ($codex) {
        $exe = Join-Path $codex.FullName 'codex.exe'
        $outFile = Join-Path $env:TEMP 'codex-autostart-out.log'
        $errFile = Join-Path $env:TEMP 'codex-autostart-err.log'
        $process = Start-Process -FilePath $exe -ArgumentList 'app' -Wait -PassThru -NoNewWindow `
            -RedirectStandardOutput $outFile -RedirectStandardError $errFile
        $output = ''
        foreach ($f in @($outFile, $errFile)) {
            if (Test-Path -LiteralPath $f) {
                $output += ((Get-Content -LiteralPath $f -Raw -ErrorAction SilentlyContinue) + ' ')
                Remove-Item -LiteralPath $f -Force -ErrorAction SilentlyContinue
            }
        }
        Write-Log ("codex app gestartet ueber {0} (exit={1}) {2}" -f $exe, $process.ExitCode, (($output.Trim()) -replace '\s+', ' '))
        exit 0
    }

    # Rueckfall: registriertes Store-Paket per AppUserModelID starten
    $pkg = Get-AppxPackage -Name 'OpenAI.Codex' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($pkg) {
        $aumid = '{0}!App' -f $pkg.PackageFamilyName
        Start-Process -FilePath (Join-Path $env:WINDIR 'explorer.exe') -ArgumentList "shell:AppsFolder\$aumid" -WindowStyle Hidden
        Write-Log ("Desktop-App ueber AUMID gestartet: {0}" -f $aumid)
        exit 0
    }

    Write-Log 'FEHLER: weder codex.exe noch Store-Paket gefunden - App nicht gestartet.'
    exit 1
}
catch {
    Write-Log ("FEHLER: {0}" -f $_.Exception.Message)
    exit 1
}
