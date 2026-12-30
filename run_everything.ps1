# Gets the other engineering programs (first time only), then runs all nine parts.
$ErrorActionPreference = "Continue"; Set-Location $PSScriptRoot; $env:PYTHONIOENCODING = "utf-8"; $env:PYTHONPATH = ""
$log = Join-Path $PSScriptRoot "tools_log.txt"; Set-Content $log "Started $(Get-Date)" -Encoding utf8
function Say($t) { Write-Host $t; Add-Content $log $t -Encoding utf8 }
$py = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Say "STOPPED: run RUN_ME first."; exit 1 }
& $py -u setup_tools.py 2>&1 | ForEach-Object { Say "$_" }
Say "Running all nine parts..."
& $py -u run_all.py 2>&1 | ForEach-Object { Say "$_" }
if (Test-Path "results\report.html") { Start-Process "results\report.html" }
Say "FINISHED $(Get-Date)"
