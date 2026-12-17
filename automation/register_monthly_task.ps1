<#
.SYNOPSIS
    Richtet die Windows-Aufgabe fuer den woechentlichen Benchmark-Abgleich ein.

.DESCRIPTION
    OpenCode V2 hat keinen eigenen Cron. Diese Aufgabe loest montags um
    14:00 Uhr (Ortszeit) automation\start_monthly_run.ps1 aus, die den Lauf
    headless ueber `opencode run` startet und Status/Protokoll unter
    review\monthly-runs\ schreibt.

    Die Anlage erfolgt ueber die COM-Schnittstelle der Aufgabenplanung
    (Schedule.Service). Die vorhandene COM-Mechanik wird beibehalten; ein
    Wechsel zum Cmdlet New-ScheduledTaskTrigger ist nicht noetig, weil der
    Wochen-Trigger ueber COM direkt gesetzt wird. Das Skript registriert die
    Aufgabe nur; es startet keinen Lauf. Mit -Remove wird sie entfernt.

.EXAMPLE
    pwsh -NoProfile -File .\automation\register_monthly_task.ps1

.EXAMPLE
    pwsh -NoProfile -File .\automation\register_monthly_task.ps1 -Remove
#>
param(
    # TaskName bewusst unveraendert: ein erneutes Ausfuehren ueberschreibt die
    # bestehende Windows-Aufgabe per TASK_CREATE_OR_UPDATE direkt.
    [string] $TaskName = 'Monatlicher Benchmark-Abgleich (OpenCode)',
    [switch] $Remove
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$runner = Join-Path $root 'automation\start_monthly_run.ps1'
if (-not (Test-Path -LiteralPath $runner)) {
    throw "Runner nicht gefunden: $runner"
}

$service = New-Object -ComObject Schedule.Service
$service.Connect()
$folder = $service.GetFolder('\')

if ($Remove) {
    try {
        $folder.DeleteTask($TaskName, 0) | Out-Null
        Write-Host "Aufgabe entfernt: $TaskName"
    }
    catch {
        Write-Host "Aufgabe nicht vorhanden oder nicht loeschbar: $TaskName"
    }
    exit 0
}

# Naechster Montag 14:00 Uhr als Startgrenze des Wochentriggers.
# [int][DayOfWeek]::Monday = 1, Sonntag = 0.
$now = Get-Date
$days = (1 - [int]$now.DayOfWeek + 7) % 7
$start = $now.Date.AddHours(14).AddDays($days)
if ($start -le $now) { $start = $start.AddDays(7) }

$taskDef = $service.NewTask(0)
$taskDef.RegistrationInfo.Description = 'Woechentlicher Preis- und Benchmark-Abgleich ueber OpenCode (headless), montags 14:00 Uhr.'

$trigger = $taskDef.Triggers.Create(3)  # TASK_TRIGGER_WEEKLY
$trigger.StartBoundary = $start.ToString('yyyy-MM-ddTHH:mm:ss')
$trigger.DaysOfWeek = 2  # Montag (Bitmaske: So=1, Mo=2, Di=4, ...)
$trigger.WeeksInterval = 1
$trigger.Enabled = $true

$action = $taskDef.Actions.Create(0)  # TASK_ACTION_EXEC
$action.Path = 'powershell.exe'
$action.Arguments = '-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}"' -f $runner
$action.WorkingDirectory = $root

$settings = $taskDef.Settings
$settings.AllowHardTerminate = $true
$settings.StartWhenAvailable = $true
$settings.DisallowStartIfOnBatteries = $false
$settings.StopIfGoingOnBatteries = $false
$settings.ExecutionTimeLimit = 'PT4H'
$settings.MultipleInstances = 0  # IgnoreNew
$settings.Enabled = $true

$principal = $taskDef.Principal
$principal.UserId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal.LogonType = 3  # TASK_LOGON_INTERACTIVE_TOKEN
$principal.RunLevel = 0   # TASK_RUNLEVEL_LUA (kein Admin)

# 6 = TASK_CREATE_OR_UPDATE, 3 = interaktive Anmeldung des aktuellen Benutzers
$null = $folder.RegisterTaskDefinition($TaskName, $taskDef, 6, $null, $null, 3)

$info = Get-ScheduledTaskInfo -TaskName $TaskName
Write-Host "Aufgabe eingerichtet: $TaskName"
Write-Host "Naechster Start: $($info.NextRunTime.ToString('yyyy-MM-dd HH:mm'))"
Write-Host "Runner: $runner"
Write-Host 'Hinweis: Status nach einem Lauf mit python tools\check_monthly_run_status.py pruefen.'
