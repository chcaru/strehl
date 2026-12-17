$ErrorActionPreference = 'Continue'
# Candidate 17: the package, as candidate 16's (scripts/package-desktop.ps1, --release --locked inside it).
# One target folder for the package and the suites: c17\target.
while (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { Start-Sleep -Seconds 30 }
$idle = powershell -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\root\idle.ps1
$jobs = if ($idle -match 'idle_s=([\d,]+) wow=0' -and [int]($Matches[1] -replace ',', '') -ge 300) { '8' } else { '4' }
"idle: $idle -> CARGO_BUILD_JOBS=$jobs ($(Get-Date -Format s))" | Out-File C:\strehl-scratch\impl\integration\c17\package.log
$env:CARGO_BUILD_JOBS = $jobs
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_PROFILE_TEST_DEBUG = 'line-tables-only'
$env:NASM = 'C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
$env:PATH = 'C:\Users\chris\AppData\Local\bin\NASM;' + $env:PATH
Set-Location C:\strehl-scratch\impl\wt\integration
& pwsh -NoProfile -File scripts\package-desktop.ps1 -Destination C:\strehl-scratch\impl\integration\c17\package -TargetDirectory C:\strehl-scratch\impl\integration\c17\target *>> C:\strehl-scratch\impl\integration\c17\package.log
"package exit $LASTEXITCODE ($(Get-Date -Format s))" | Out-File -Append C:\strehl-scratch\impl\integration\c17\package.log
