<#
.SYNOPSIS
    Startet den monatlichen Abgleich im Hintergrund über OpenCode.

.DESCRIPTION
    Der Termin wird extern ausgelöst (Windows-Aufgabenplanung, 1. des Monats 14:00).
    OpenCode selbst hat keinen Cron. Dieses Skript ist die einzige Stelle, die
    Modell, Prompt und Protokollpfad festlegt. Der Prompt liegt als einzige Quelle
    in automation\monthly-prompt.md.

    --auto ist für den unbeaufsichtigten Lauf nötig: es genehmigt alle nicht
    ausdrücklich verweigerten Berechtigungen. Die global deny-Regeln bleiben wirksam.
    Der Rohlog liegt unter review\monthly-runs und wird nicht versioniert;
    die Statusdatei mit dem Ergebnis wird versioniert.
#>
param(
    [string] $RunDate = (Get-Date -Format 'yyyy-MM-dd'),
    [string] $Model = $env:MONTHLY_RUN_MODEL,
    [switch] $CatchUp
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$promptPath = Join-Path $root 'automation\monthly-prompt.md'
$recordDir = Join-Path $root 'review\monthly-runs'
New-Item -ItemType Directory -Path $recordDir -Force | Out-Null

$prompt = (Get-Content -LiteralPath $promptPath -Raw).Trim()
if ($CatchUp) {
    $prompt = "Nachhollauf: $prompt"
}
if ([string]::IsNullOrWhiteSpace($Model)) {
    $Model = 'opencode/gpt-6-luna'
}

$opencode = (Get-Command opencode -ErrorAction Stop).Source
$runArgs = @('run', '--agent', 'general', '--title', "Monatlicher Preis- und Benchmark-Abgleich $RunDate", '--model', $Model, '--auto', $prompt)

$logPath = Join-Path $recordDir "$RunDate.log"
$startedAt = (Get-Date).ToUniversalTime().ToString('o')

& $opencode @runArgs 2>&1 | Tee-Object -LiteralPath $logPath
$exitCode = $LASTEXITCODE

$status = if ($exitCode -eq 0) { 'completed' } else { 'failed' }
$record = [ordered]@{
    run_date   = $RunDate
    started_at = $startedAt
    finished_at = (Get-Date).ToUniversalTime().ToString('o')
    model      = $Model
    catch_up   = [bool] $CatchUp
    status     = $status
    exit_code  = $exitCode
    log        = "review\monthly-runs\$RunDate.log"
}
$recordPath = Join-Path $recordDir "$RunDate.json"
$record | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $recordPath -Encoding UTF8

Write-Host "Laufstatus: $status; Protokoll: $($record | ConvertTo-Json -Compress)"
exit $exitCode
