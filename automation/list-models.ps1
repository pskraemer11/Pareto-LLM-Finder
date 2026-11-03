<#
KANONISCHE FUNDSTELLE: Diese Datei ist die einzige Kopie des Inventarskripts und liegt im
versionierten Projektordner. Die Ausgaben (gguf-liste.txt, model-list.json,
artificial-analysis-models.json) entstehen weiterhin im Modellwurzelverzeichnis
D:\LLM-Modelle\Llama-GGUF (Parameter -ModelsRoot). Keine weitere Kopie des Skripts
anlegen - sonst entstehen zwei Wahrheiten.
#>
<#
.SYNOPSIS
  Erzeugt die drei Inventurdateien im LM-Studio-Modellordner.

.DESCRIPTION
  1. gguf-liste.txt              - alle GGUF-Dateien im Ordner (Dateisystem-Scan)
  2. model-list.json              - LM-Studio-Modellliste: bevorzugt `lms ls --json` aus dem zur laufenden
                                    App gehoerenden Binary, sonst die lokale API
                                    (http://localhost:1234/api/v1/models mit Bearer-Token aus LM_API_TOKEN),
                                    sonst eine aus dem Dateisystem abgeleitete Liste (als "derived" gekennzeichnet)
  3. artificial-analysis-models.json - vollstaendiger Free-Tier-Datensatz der Artificial-Analysis-API
                                    (alle Seiten bis has_more = false)

  Voraussetzung: der llmster-Daemon muss laufen (Aufgabe "LLMStudio Daemon (llmster)" bei der Anmeldung).
  Die aeltere Aufgabe "LMStudioDaemon" zeigt auf eine geloeschte llmster-Version und schlaegt deshalb fehl.

  Warum das Binary nicht ueber den PATH aufgeloest wird: im Benutzerverzeichnis liegen mehrere
  lms.exe (veraltetes llmster-Bundle vom 06.10.2026, das aktuelle der App vom 31.10.2026 und eine
  Kopie aus Bionic). Das veraltete Bundle spricht ein inkompatibles RPC-Protokoll und bleibt ohne
  Antwort haengen. Deshalb wird zuerst das Binary der laufenden App verwendet.

  Artificial Analysis nutzt den aktuellen Free-Endpunkt
  https://artificialanalysis.ai/api/v2/language/models/free. Die geerbten /api/v2/data/*-Endpunkte
  werden am 04.11.2026 abgeschaltet und liefern danach HTTP 410.

  Stand 03.11.2026: intelligence_index_version = 5; evaluations.artificial_analysis_intelligence_index,
  evaluations.artificial_analysis_coding_index und evaluations.artificial_analysis_agentic_index sind die
  weiterhin genutzten Kompositwerte; zusaetzlich liefert der Free-Tier sechs weitere Domänen-Indizes.
  Nur ein Teil der Free-Tier-Modelle fuehrt ueberhaupt einen Indexwert.

  API-Schluessel werden ausschliesslich aus Umgebungsvariablen gelesen und nie ausgegeben.
#>
[CmdletBinding()]
param(
    [string]$ModelsRoot = 'D:\LLM-Modelle\Llama-GGUF',
    [string]$AaApiKeyVariable = 'ARTIFICIAL_ANALYSIS_API_KEY',
    [string]$LmApiTokenVariable = 'LM_API_TOKEN',
    [int]$LmsTimeoutSeconds = 30,
    [switch]$SkipArtificialAnalysis
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$ggufListPath = Join-Path $ModelsRoot 'gguf-liste.txt'
$modelListPath = Join-Path $ModelsRoot 'model-list.json'
$aaListPath = Join-Path $ModelsRoot 'artificial-analysis-models.json'
$aaEndpoint = 'https://artificialanalysis.ai/api/v2/language/models/free'

function Get-EnvironmentValue([string]$Name) {
    $value = [Environment]::GetEnvironmentVariable($Name, 'Process')
    if (-not $value) { $value = [Environment]::GetEnvironmentVariable($Name, 'User') }
    if (-not $value) { $value = [Environment]::GetEnvironmentVariable($Name, 'Machine') }
    return $value
}

function Get-Quantization([string]$FileName) {
    $m = [regex]::Match($FileName, '(?i)(MXFP4|NVFP4|TQ\d+_\d+|IQ\d+_[A-Z0-9]+|Q\d+_[A-Z0-9_]+|BF16|FP16|F16|F32)')
    if ($m.Success) { return $m.Groups[1].Value.ToUpperInvariant() }
    return $null
}

function Get-LmsExecutable {
    # Kompatibilitaet (Stand 03.11.2026, geprueft):
    #  - ~\.lmstudio\bin\lms.exe (29.10.2026, CLI der installierten App) spricht mit dem llmster-Daemon 0.0.25 -> funktioniert.
    #  - ~\.lmstudio\llmster\0.0.25-1\.bundle\lms.exe (06.10.2026, der PATH-Eintrag) haengt gegen jeden Daemon -> nicht verwenden.
    #  - die lms.exe aus Bionic gehoert zu einer anderen Anwendung -> nicht verwenden.
    # Voraussetzung fuer den CLI-Aufruf ist der laufende llmster-Daemon (Aufgabe "LLMStudio Daemon (llmster)").
    $candidates = @(
        (Join-Path $HOME '.lmstudio\bin\lms.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\LM Studio\resources\app\.webpack\lms.exe')
    )
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate) { return $candidate }
    }
    return $null
}

function Invoke-LmsLsJson {
    param([int]$TimeoutSeconds)
    $exe = Get-LmsExecutable
    if (-not $exe) { return $null }
    $token = [guid]::NewGuid().ToString('N')
    $outFile = Join-Path ([IO.Path]::GetTempPath()) "lms-ls-$token.json"
    $errFile = Join-Path ([IO.Path]::GetTempPath()) "lms-ls-$token.err"
    try {
        $proc = Start-Process -FilePath $exe -ArgumentList @('ls', '--json') -NoNewWindow -PassThru `
            -RedirectStandardOutput $outFile -RedirectStandardError $errFile
        if (-not $proc.WaitForExit($TimeoutSeconds * 1000)) {
            try { $proc.Kill($true) } catch { }
            return $null
        }
        if ($proc.ExitCode -ne 0) { return $null }
        $text = Get-Content -LiteralPath $outFile -Raw -ErrorAction SilentlyContinue
        if ([string]::IsNullOrWhiteSpace($text)) { return $null }
        return ($text | ConvertFrom-Json)
    }
    catch { return $null }
    finally { Remove-Item -LiteralPath $outFile, $errFile -Force -ErrorAction SilentlyContinue }
}

function Invoke-LmStudioApi {
    $token = Get-EnvironmentValue 'LM_API_TOKEN'
    if (-not $token) { return $null }
    try {
        $response = Invoke-RestMethod -Uri 'http://localhost:1234/api/v1/models' `
            -Headers @{ Authorization = "Bearer $token" } -TimeoutSec 20
        $rows = if ($response.models) { @($response.models) } elseif ($response.data) { @($response.data) } else { @() }
        if ($rows.Count -eq 0) { return $null }
        # Die API nutzt snake_case und liefert keinen Dateipfad; auf das lms-Format abbilden.
        return @($rows | ForEach-Object {
                [pscustomobject]@{
                    type             = $_.type
                    modelKey         = if ($_.modelKey) { $_.modelKey } else { $_.key }
                    format           = $_.format
                    publisher        = $_.publisher
                    displayName      = if ($_.displayName) { $_.displayName } else { $_.display_name }
                    path             = $_.path
                    sizeBytes        = if ($null -ne $_.sizeBytes) { $_.sizeBytes } else { $_.size_bytes }
                    maxContextLength = if ($null -ne $_.maxContextLength) { $_.maxContextLength } else { $_.max_context_length }
                    paramsString     = if ($_.paramsString) { $_.paramsString } else { $_.params_string }
                    quantization     = $_.quantization
                    architecture     = $_.architecture
                    capabilities     = $_.capabilities
                    description      = $_.description
                    source           = 'lm-studio-api'
                }
            })
    }
    catch { return $null }
}

function Get-DerivedModelList {
    param([string[]]$Files)
    $items = [System.Collections.Generic.List[object]]::new()
    foreach ($file in $Files) {
        $relative = $file.Substring($ModelsRoot.Length).TrimStart('\', '/')
        $parts = $relative -split '\\'
        $publisher = if ($parts.Count -ge 3) { $parts[0] } else { 'unbekannt' }
        $repository = if ($parts.Count -ge 3) { $parts[1] } else { [IO.Path]::GetFileNameWithoutExtension($file) }
        $item = Get-Item -LiteralPath $file
        $items.Add([pscustomobject]@{
                type             = 'llm'
                modelKey         = "$publisher/$repository"
                format           = 'gguf'
                publisher        = $publisher
                displayName      = $repository
                path             = $file
                sizeBytes        = $item.Length
                lastModified     = $item.LastWriteTimeUtc.ToString('o')
                quantization     = [pscustomobject]@{ name = (Get-Quantization $item.Name) }
                source           = 'derived-from-filesystem'
            })
    }
    return $items
}

# --- 1) GGUF-Dateiliste ---
$files = @(Get-ChildItem -Path (Join-Path $ModelsRoot '*') -Recurse -File -Filter '*.gguf' -ErrorAction SilentlyContinue |
        Sort-Object FullName | Select-Object -ExpandProperty FullName)
$files | Set-Content -LiteralPath $ggufListPath -Encoding UTF8
Write-Host ("[1] {0} GGUF-Dateien -> {1}" -f $files.Count, $ggufListPath)

# --- 2) LM-Studio-Modellliste ---
$modelSource = 'lms'
$models = Invoke-LmsLsJson -TimeoutSeconds $LmsTimeoutSeconds
if (-not $models) {
    $modelSource = 'api'
    $models = Invoke-LmStudioApi
}
if (-not $models) {
    $modelSource = 'derived-from-filesystem'
    $models = Get-DerivedModelList -Files $files
}
# Absolute Pfade ergaenzen: lms liefert Pfade relativ zum Modellwurzelverzeichnis.
$resolved = @($models | ForEach-Object {
        $raw = $_.path
        $absolute = $null
        if ($raw) {
            $absolute = if ([IO.Path]::IsPathRooted($raw)) { $raw } else { Join-Path $ModelsRoot $raw }
        }
        $_ | Add-Member -NotePropertyName 'pathAbsolute' -NotePropertyValue $absolute -Force
        $_
    })
$models = $resolved

$modelList = [pscustomobject]@{
    source           = $modelSource
    generatedAtUtc   = (Get-Date).ToUniversalTime().ToString('o')
    modelsRoot       = $ModelsRoot
    ggufFileCount    = $files.Count
    models           = @($models)
}
$modelList | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $modelListPath -Encoding UTF8
Write-Host ("[2] {0} Modelle (Quelle: {1}) -> {2}" -f @($models).Count, $modelSource, $modelListPath)

# --- 3) Artificial Analysis (Free-Tier, alle Seiten) ---
$aaStatus = 'uebersprungen'
$aaRecords = 0
$aaVersion = $null
$aaTier = $null
if (-not $SkipArtificialAnalysis) {
    $aaKey = Get-EnvironmentValue $AaApiKeyVariable
    if (-not $aaKey) {
        $aaStatus = "fehlende Umgebungsvariable $AaApiKeyVariable"
    }
    else {
        $records = [System.Collections.Generic.List[object]]::new()
        $page = 1
        $pagesFetched = 0
        $pagination = $null
        while ($page -le 25) {
            $uri = "$aaEndpoint`?page=$page"
            $response = Invoke-RestMethod -Uri $uri -Headers @{ 'x-api-key' = $aaKey; Accept = 'application/json' } -TimeoutSec 90
            foreach ($row in @($response.data)) { $records.Add($row) }
            $pagination = $response.pagination
            $aaVersion = $response.intelligence_index_version
            $aaTier = $response.tier
            $pagesFetched++
            if (-not $response.pagination.has_more) { break }
            $page++
        }
        $aaRecords = $records.Count
        $payload = [pscustomobject]@{
            source                    = 'artificial-analysis-free-api'
            endpoint                  = $aaEndpoint
            retrievedAtUtc            = (Get-Date).ToUniversalTime().ToString('o')
            tier                      = $aaTier
            intelligence_index_version = $aaVersion
            pagination                = [pscustomobject]@{
                pages_fetched = $pagesFetched
                records       = $records.Count
                page_size     = $pagination.page_size
                total_pages   = $pagination.total_pages
                has_more      = $false
            }
            data                       = @($records)
        }
        $payload | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $aaListPath -Encoding UTF8
        $aaStatus = 'ok'
    }
}
Write-Host ("[3] Artificial Analysis: {0} ({1} Datensaetze, Indexversion {2}) -> {3}" -f $aaStatus, $aaRecords, $aaVersion, $aaListPath)

[pscustomobject]@{
    ggufFiles       = $files.Count
    modelListSource = $modelSource
    modelCount      = @($models).Count
    aaStatus        = $aaStatus
    aaRecords       = $aaRecords
    aaIndexVersion  = $aaVersion
    aaOutput        = $aaListPath
    ggufListOutput  = $ggufListPath
    modelListOutput = $modelListPath
} | ConvertTo-Json -Depth 6
