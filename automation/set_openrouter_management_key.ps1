<#
.SYNOPSIS
  Setzt OPENROUTER_MANAGEMENT_KEY in der User-Umgebung und prüft die Berechtigung.

.DESCRIPTION
  Der OpenRouter-Management-Schlüssel wird ausschließlich interaktiv abgefragt und
  nicht in Dateien, Skripten, Logs oder Chatnachrichten geschrieben. Das Skript
  setzt die Variable im User-Scope der Windows-Umgebung und prüft anschließend
  den Zugriff auf https://openrouter.ai/api/v1/benchmarks.

  WICHTIG: Nach dem Setzen muss die Codex-App neu gestartet werden. Ein bereits
  laufender Prozess erbt die User-Umgebung nicht - sonst meldet der
  Automationslauf weiterhin "OPENROUTER_MANAGEMENT_KEY is not available".

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File .\set_openrouter_management_key.ps1
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$varName = 'OPENROUTER_MANAGEMENT_KEY'
$probeUrl = 'https://openrouter.ai/api/v1/benchmarks?source=artificial-analysis&task_type=intelligence'

function Test-ManagementKey {
    param([Parameter(Mandatory)][string]$Key)

    $headers = @{
        Accept       = 'application/json'
        Authorization = "Bearer $Key"
        'User-Agent' = 'codex-automation-setup/1.0'
    }
    try {
        $response = Invoke-RestMethod -Uri $probeUrl -Headers $headers -Method Get -TimeoutSec 60
    }
    catch {
        $status = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { '?' }
        return [pscustomobject]@{ Ok = $false; Status = $status; ModelCount = $null; Source = $null }
    }
    $meta = $response.meta
    return [pscustomobject]@{
        Ok         = ($meta.source -eq 'artificial-analysis' -and $meta.task_type -eq 'intelligence')
        Status     = 200
        ModelCount = $meta.model_count
        Source     = $meta.source
    }
}

Write-Host "OpenRouter-Management-Schlüssel für die AA-Benchmark-Schnittstelle."
$secure = Read-Host -Prompt "$varName (Eingabe bleibt verdeckt)" -AsSecureString
$plain = [System.Net.NetworkCredential]::new('', $secure).Password

if ([string]::IsNullOrWhiteSpace($plain)) {
    Write-Error 'Keine Eingabe - Abbruch ohne Änderung.'
    exit 1
}

Write-Host 'Prüfe Berechtigung gegen /api/v1/benchmarks ...'
$check = Test-ManagementKey -Key $plain

if (-not $check.Ok) {
    Write-Error ("Prüfung fehlgeschlagen (HTTP {0}). Der Schlüssel wurde NICHT gesetzt." -f $check.Status)
    exit 2
}

[Environment]::SetEnvironmentVariable($varName, $plain, 'User')
Write-Host ("OK - {0} in der User-Umgebung gesetzt. Benchmarks-Test: HTTP {1}, model_count={2}, source={3}" -f `
        $varName, $check.Status, $check.ModelCount, $check.Source)

# Klartext nicht länger im Speicher halten
$plain = $null
Write-Host 'Hinweis: Codex-App neu starten, damit der Automationslauf die Variable erbt.'
