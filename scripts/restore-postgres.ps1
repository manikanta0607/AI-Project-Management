param(
    [Parameter(Mandatory = $true)]
    [string]$DumpFile
)

if (-not (Test-Path $DumpFile)) {
    throw "Dump file not found: $DumpFile"
}
Write-Host "Restore will overwrite the configured taskpilot database."
$confirmation = Read-Host "Type RESTORE to continue"
if ($confirmation -ne "RESTORE") {
    throw "Restore cancelled."
}

Get-Content $DumpFile -Raw -Encoding Byte | docker compose -f docker-compose.prod.yml exec -T postgres pg_restore -U $env:POSTGRES_USER -d taskpilot --clean --if-exists
