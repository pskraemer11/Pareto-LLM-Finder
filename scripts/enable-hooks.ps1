<#
.SYNOPSIS
    Aktiviert die Git-Hooks dieses Repositories fuer diese Arbeitskopie.
.DESCRIPTION
    Setzt drei lokale Git-Werte: core.hooksPath auf .githooks, core.autocrlf
    auf false und core.eol auf lf. Alle drei sind lokale Konfiguration und
    muessen fuer jede neue Arbeitskopie wiederholt werden. Die Zeilenenden
    gehoeren dazu: .gitattributes schuetzt nur den Checkout, core.autocrlf
    entscheidet ueber die Umwandlung beim Hinzufuegen.
#>
[CmdletBinding()]
param()

$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    if (-not (Test-Path .githooks)) {
        throw ".githooks not found in $root"
    }
    git config core.hooksPath .githooks
    if ($LASTEXITCODE -ne 0) {
        throw "git config core.hooksPath failed"
    }
    git config core.autocrlf false
    if ($LASTEXITCODE -ne 0) {
        throw "git config core.autocrlf failed"
    }
    git config core.eol lf
    if ($LASTEXITCODE -ne 0) {
        throw "git config core.eol failed"
    }
    Write-Output "core.hooksPath = $(git config --get core.hooksPath)"
    Write-Output "core.autocrlf = $(git config --get core.autocrlf)"
    Write-Output "core.eol = $(git config --get core.eol)"
}
finally {
    Pop-Location
}
