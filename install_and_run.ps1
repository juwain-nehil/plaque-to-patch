# Installs the tools inside this folder only, then runs the project. Everything is written to install_log.txt
$ErrorActionPreference = "Continue"; Set-Location $PSScriptRoot
$log = Join-Path $PSScriptRoot "install_log.txt"; Set-Content $log "Started $(Get-Date)" -Encoding utf8
function Say($t) { Write-Host $t; Add-Content $log $t -Encoding utf8 }
$os = Get-CimInstance Win32_OperatingSystem; $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$free = [math]::Round((Get-PSDrive C).Free / 1GB, 1)
Say "Windows: $($os.Caption) build $($os.BuildNumber)"
Say "Processor: $($cpu.Name), $($cpu.NumberOfLogicalProcessors) threads"
Say "Memory: $([math]::Round($os.TotalVisibleMemorySize / 1MB, 1)) GB"
Say "Free disk space: $free GB"
if ($free -lt 5) { Say "STOPPED: less than 5 GB free."; exit 1 }
function FindPy {
  foreach ($v in "3.12","3.13","3.11") { try { $p = & py "-$v" -c "import sys; print(sys.executable)" 2>$null; if ($LASTEXITCODE -eq 0 -and $p) { return $p } } catch {} }
  foreach ($p in "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe","C:\Program Files\Python312\python.exe","$env:LOCALAPPDATA\Programs\Python\Python313\python.exe") { if (Test-Path $p) { return $p } }
  return $null
}
$base = FindPy
if (-not $base) {
  Say "Python not found, installing Python 3.12 for this user..."
  & winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements 2>&1 | Out-Null
  $base = FindPy
}
if (-not $base) { Say "STOPPED: Python 3.12 could not be installed."; exit 1 }
Say "Python: $base"
if (-not (Test-Path "venv\Scripts\python.exe")) { & $base -m venv venv }
$py = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
foreach ($p in "cadquery","gmsh","scikit-fem","matplotlib","pymatgen","ase","lammps","pybamm") {
  Write-Host "Installing $p ..."
  $o = & $py -m pip install --disable-pip-version-check --only-binary=:all: $p 2>&1 | Out-String
  if ($LASTEXITCODE -eq 0) { Say "Installed: $p" } else { Say "FAILED: $p"; Say $o.Substring([math]::Max(0, $o.Length - 800)) }
}
Say "Running the project..."
& $py run_all.py 2>&1 | ForEach-Object { Say "$_" }
if (Test-Path "results\report.html") { Start-Process "results\report.html" }
Say "FINISHED $(Get-Date)"
