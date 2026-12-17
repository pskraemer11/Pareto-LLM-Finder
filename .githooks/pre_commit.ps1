<#
.SYNOPSIS
    Pre-Commit-Pruefung fuer das Projekt "automatisierter Benchmark-Abgleich".

.DESCRIPTION
    Blockierend: Whitespace-Fehler, Geheimnis-Muster in den gestagten Texten,
    Ruff-Befunde und die Abweichung der SHA-256-Tabelle im PROJECT_MANIFEST.md.

    Diagnoseausgaben geben niemals Trefferinhalte wieder.
#>
param ()

$ErrorActionPreference = 'Stop'
$repoRoot = (git rev-parse --show-toplevel).Trim()
Set-Location -LiteralPath $repoRoot

function Write-Info([string]$Message) { Write-Host "[pre-commit] $Message" -ForegroundColor Cyan }
function Write-Fail([string]$Message) { Write-Host "[pre-commit BLOCKIERT] $Message" -ForegroundColor Red; exit 1 }

Write-Info 'Whitespace-Pruefung ...'
# Markdown nutzt zwei Leerzeichen am Zeilenende als Zeilenumbruch - dort kein Whitespace-Gate.
git diff --cached --check -- . ':(exclude)*.md' ':(exclude)*.csv' ':(exclude)*.bak'
if ($LASTEXITCODE -ne 0) { Write-Fail 'Whitespace-Fehler in den gestagten Aenderungen.' }

Write-Info 'Geheimnis-Pruefung der gestagten Texte ...'
$patterns = @(
    'sk-or-v1-[A-Za-z0-9_\-]{16,}',
    'sk-[A-Za-z0-9_\-]{32,}',
    'x-api-key\s*[:=]\s*[A-Za-z0-9_\-]{16,}',
    '(?i)(OPENROUTER|ARTIFICIAL_ANALYSIS)_[A-Z_]*KEY\s*=\s*\S+',
    'Bearer\s+[A-Za-z0-9_\-]{24,}'
)
$staged = @(git -c core.quotepath=false diff --cached --name-only --diff-filter=ACMR)
$hits = 0
foreach ($file in $staged) {
    if ([IO.Path]::GetExtension($file) -notin @('.md', '.py', '.toml', '.json', '.csv', '.txt', '.yaml', '.yml', '.ps1')) { continue }
    $indexLines = @(& git cat-file -p ":$file")
    if ($LASTEXITCODE -ne 0) { Write-Fail ("Index-Inhalt konnte nicht gelesen werden: {0}. Inhalte werden nicht ausgegeben." -f $file) }
    foreach ($pattern in $patterns) {
        $found = $indexLines | Select-String -Pattern $pattern -AllMatches -ErrorAction SilentlyContinue
        if ($found) {
            $hits += $found.Count
            Write-Fail ("Verdaechtiges Muster in {0} (Typ {1}). Inhalte werden nicht ausgegeben." -f $file, $pattern.Split('[')[0])
        }
    }
}
if ($hits -eq 0) { Write-Info 'keine Geheimnis-Muster gefunden.' }

Write-Info 'TOML-Pruefung ...'
& python -c "import tomllib,pathlib,sys; [tomllib.loads(pathlib.Path(p).read_text(encoding='utf-8')) for p in sys.argv[1:]]" automation/automation.toml
if ($LASTEXITCODE -ne 0) { Write-Fail 'automation/automation.toml ist kein gueltiges TOML.' }

Write-Info 'Ruff-Pruefung ...'
& python -m ruff check .
if ($LASTEXITCODE -ne 0) { Write-Fail 'Ruff hat Befunde gemeldet (siehe Ausgabe oben).' }

if (Test-Path -LiteralPath 'PROJECT_MANIFEST.md') {
    Write-Info 'Pruefnachweis im lokalen PROJECT_MANIFEST.md ...'
    & python tools/check_manifest_hashes.py
    if ($LASTEXITCODE -ne 0) { Write-Fail 'SHA-256-Tabelle im lokalen PROJECT_MANIFEST.md passt nicht zum Stand. Aktualisieren mit: python tools\check_manifest_hashes.py --update' }
} else {
    Write-Info 'kein lokales PROJECT_MANIFEST.md vorhanden - Pruefnachweis uebersprungen.'
}

Write-Info 'Pruefung beendet.'
