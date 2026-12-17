<#
.SYNOPSIS
    Startet den woechentlichen Abgleich im Hintergrund ueber OpenCode.

.DESCRIPTION
    Der Termin wird extern ausgeloest (Windows-Aufgabenplanung, montags 14:00 Uhr).
    OpenCode selbst hat keinen Cron. Dieses Skript ist die einzige Stelle, die
    Modell, Prompt und Protokollpfad festlegt. Der Prompt liegt als einzige Quelle
    in automation\monthly-prompt.md.

    --auto ist fuer den unbeaufsichtigten Lauf noetig: es genehmigt alle nicht
    ausdrucklich verweigerten Berechtigungen. Die global deny-Regeln bleiben wirksam.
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

$prompt = (Get-Content -LiteralPath $promptPath -Raw -Encoding UTF8).Trim()
$runId = "$RunDate-" + (Get-Date).ToUniversalTime().ToString('HHmmss')
if ($CatchUp) {
    $prompt = "Nachhollauf: $prompt"
}
$prompt = "Lauf-ID: $runId`n$prompt"
if ([string]::IsNullOrWhiteSpace($Model)) {
    $Model = 'opencode/gpt-6-luna'
}

$opencode = (Get-Command opencode -ErrorAction Stop).Source
$runArgs = @('run', '--agent', 'general', '--title', "Woechentlicher Preis- und Benchmark-Abgleich $RunDate", '--model', $Model, '--auto', $prompt)

$logPath = Join-Path $recordDir "$RunDate.log"
$startedAt = (Get-Date).ToUniversalTime().ToString('o')

& $opencode @runArgs 2>&1 | Tee-Object -LiteralPath $logPath
$exitCode = $LASTEXITCODE

$status = if ($exitCode -eq 0) { 'completed' } else { 'failed' }
# $status ist der Prozessstatus des Wrappers (Exitcode), nicht der fachliche Laufstatus.
# Den fachlichen Status (SUCCESS/PARTIAL_SUCCESS/NO_UPDATE/FAILED) dokumentiert der Lauf
# in automation\memory.md; tools\check_monthly_run_status.py wertet beide getrennt aus.
$record = [ordered]@{
    run_date   = $RunDate
    run_id     = $runId
    started_at = $startedAt
    finished_at = (Get-Date).ToUniversalTime().ToString('o')
    model      = $Model
    catch_up   = [bool] $CatchUp
    status     = $status
    status_scope = 'process_exit'
    exit_code  = $exitCode
    log        = "review\monthly-runs\$RunDate.log"
}
$recordPath = Join-Path $recordDir "$RunDate.json"
[IO.File]::WriteAllText($recordPath, ($record | ConvertTo-Json -Depth 4), [Text.UTF8Encoding]::new($false))

Write-Host "Laufstatus: $status; Protokoll: $($record | ConvertTo-Json -Compress)"
exit $exitCode
