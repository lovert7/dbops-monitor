$ProjectDir = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $ProjectDir "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$Log = Join-Path $LogDir "collect.log"
$Python = Join-Path $ProjectDir ".venv\Scripts\python.exe"

$created = $false
$mutex = New-Object System.Threading.Mutex($true, "dbops_collect_lock", [ref]$created)
if (-not $created) {
    Add-Content $Log "$(Get-Date -Format o) SKIP previous run still active"
    exit 0
}
try {
    Set-Location $ProjectDir
    Add-Content $Log "$(Get-Date -Format o) START"
    & $Python -m app.collectors 2>&1 | ForEach-Object { Add-Content $Log $_ }
    $rc = $LASTEXITCODE
    Add-Content $Log "$(Get-Date -Format o) END exit=$rc"
    exit $rc
}
finally {
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
