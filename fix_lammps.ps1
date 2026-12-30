# Puts the official stand-alone LAMMPS (no administrator rights, no MPI) in this folder, then runs the whole project again.
$ErrorActionPreference = "Continue"; $ProgressPreference = "SilentlyContinue"; Set-Location $PSScriptRoot
$log = Join-Path $PSScriptRoot "fix_log.txt"; Set-Content $log "Started $(Get-Date)" -Encoding utf8
function Say($t) { Write-Host $t; Add-Content $log $t -Encoding utf8 }
$url = "https://github.com/lammps/lammps/releases/download/stable_22Jul2025/LAMMPS-Win10-64bit-GUI-22Jul2025.exe"
$sum = "40109AD6487148CA9C995365021A47CCECA08FB99AEB34EB88EE6F28E842DE69"   # published on lammps.org
$exe = Join-Path $PSScriptRoot "lammps_setup.exe"; $app = Join-Path $PSScriptRoot "lammps_app"
if (-not (Test-Path "$app\bin\lmp.exe")) {
  Say "Downloading LAMMPS from its official GitHub page..."
  & curl.exe -L --fail --silent --show-error --retry 3 -o $exe $url 2>&1 | ForEach-Object { Say "$_" }
  if (-not (Test-Path $exe)) { Say "STOPPED: download failed."; exit 1 }
  if ((Get-FileHash $exe -Algorithm SHA256).Hash -ne $sum) { Say "STOPPED: the file does not match the published checksum."; Remove-Item $exe; exit 1 }
  Say "Checksum matches the one on lammps.org. Installing..."
  $p = Start-Process $exe -ArgumentList "/S /D=$app" -PassThru
  if (-not $p.WaitForExit(240000)) { Say "Installer is still running after 4 minutes: it may be waiting for a click." }
  Say "Installer exit code: $($p.ExitCode)"
}
$lmp = "$app\bin\lmp.exe"
if (-not (Test-Path $lmp)) {
  $f = Get-ChildItem $app, "$env:LOCALAPPDATA" -Recurse -Depth 4 -Filter lmp.exe -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($f) { $lmp = $f.FullName }
}
if (Test-Path $lmp) { $env:LMP_EXE = $lmp; Say "LAMMPS: $lmp" } else { Say "FAILED: lmp.exe not found" }
Say "Running the project..."
& "$PSScriptRoot\venv\Scripts\python.exe" run_all.py 2>&1 | ForEach-Object { Say "$_" }
if (Test-Path "results\report.html") { Start-Process "results\report.html" }
Say "FINISHED $(Get-Date)"
