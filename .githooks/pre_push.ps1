<#
.SYNOPSIS
    Pre-Push-Pruefung fuer das Projekt "automatisierter Benchmark-Abgleich".

.DESCRIPTION
    Blockierend: Ruff-Befunde, Python-Syntaxfehler in den projektlokalen
    Skripten und die Abweichung der SHA-256-Tabelle im PROJECT_MANIFEST.md.

    Die Pruefung ist repository-lokal und haengt nicht von der externen
    Automationsregistrierung ab. Diagnoseausgaben geben niemals Trefferinhalte
    wieder.
#>
param ()

$ErrorActionPreference = 'Stop'
$repoRoot = (git rev-parse --show-toplevel).Trim()
Set-Location -LiteralPath $repoRoot

function Write-Info([string]$Message) { Write-Host "[pre-push] $Message" -ForegroundColor Cyan }
function Write-Fail([string]$Message) { Write-Host "[pre-push BLOCKIERT] $Message" -ForegroundColor Red; exit 1 }

Write-Info 'Ruff-Pruefung ...'
& python -m ruff check .
if ($LASTEXITCODE -ne 0) { Write-Fail 'Ruff hat Befunde gemeldet (siehe Ausgabe oben).' }

Write-Info 'Python-Syntaxpruefung ...'
& python -m compileall -q automation tools
if ($LASTEXITCODE -ne 0) { Write-Fail 'Python-Syntaxpruefung fehlgeschlagen.' }

if (Test-Path -LiteralPath 'PROJECT_MANIFEST.md') {
    Write-Info 'Pruefnachweis im lokalen PROJECT_MANIFEST.md ...'
    & python tools/check_manifest_hashes.py
    if ($LASTEXITCODE -ne 0) { Write-Fail 'SHA-256-Tabelle im lokalen PROJECT_MANIFEST.md weicht ab. Aktualisieren mit: python tools\check_manifest_hashes.py --update' }
} else {
    Write-Info 'kein lokales PROJECT_MANIFEST.md vorhanden - Pruefnachweis uebersprungen.'
}

Write-Info 'Pre-Push-Pruefung beendet.'
