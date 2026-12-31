[CmdletBinding()]
param(
    [ValidateSet('verify','pilot','full','incremental','validate','dedup','coverage','snapshot')]
    [string]$Command = 'incremental',
    [string]$Day = [DateTime]::UtcNow.ToString('yyyy-MM-dd'),
    [switch]$Pilot,
    [string]$Review,
    [int]$ExcludedInvalid = 0
)
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
$previous = $env:SKILLPULSE_DATABASE_URL
try {
    $env:SKILLPULSE_DATABASE_URL = 'sqlite:///data/processed/intake.sqlite'
    $options = @($Command, '--day', $Day)
    if ($Pilot) { $options += '--pilot' }
    if ($Review) { $options += @('--review', $Review, '--excluded-invalid', $ExcludedInvalid) }
    uv run --locked python -m skillpulse.ingestion.private @options
    if ($LASTEXITCODE -ne 0) { throw "Private intake failed with exit code $LASTEXITCODE" }
} finally {
    $env:SKILLPULSE_DATABASE_URL = $previous
    Pop-Location
}

