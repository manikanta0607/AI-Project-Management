param(
    [Parameter(Mandatory = $true)]
    [string]$OutputDirectory
)

if (-not (Test-Path $OutputDirectory)) {
    New-Item -ItemType Directory -Path $OutputDirectory | Out-Null
}

$timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$outputFile = Join-Path $OutputDirectory "taskpilot-$timestamp.dump"
docker compose -f docker-compose.prod.yml exec -T postgres pg_dump -U $env:POSTGRES_USER -Fc taskpilot > $outputFile
Write-Host "PostgreSQL backup created: $outputFile"
