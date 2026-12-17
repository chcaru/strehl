$ErrorActionPreference = 'Continue'
# Candidate 18, second cut: the package into package2 (beside the first cut's), log package2.log; as candidates 16 and 17 (scripts/package-desktop.ps1, --release --locked inside).
# One target folder for the package and the suites: c18\target.
$S = 'C:\strehl-scratch\impl\integration\c18'
while (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { Start-Sleep -Seconds 30 }
$idle = powershell -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\root\idle.ps1
$jobs = if ($idle -match 'idle_s=([\d,]+) wow=0' -and [int]($Matches[1] -replace ',', '') -ge 300) { '8' } else { '4' }
"idle: $idle -> CARGO_BUILD_JOBS=$jobs ($(Get-Date -Format s))" | Out-File "$S\package2.log"
$env:CARGO_BUILD_JOBS = $jobs
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_PROFILE_TEST_DEBUG = 'line-tables-only'
$env:NASM = 'C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
$env:PATH = 'C:\Users\chris\AppData\Local\bin\NASM;' + $env:PATH
Set-Location C:\strehl-scratch\impl\wt\integration
& pwsh -NoProfile -File scripts\package-desktop.ps1 -Destination "$S\package2" -TargetDirectory "$S\target" *>> "$S\package2.log"
"package exit $LASTEXITCODE ($(Get-Date -Format s))" | Out-File -Append "$S\package2.log"
