$ErrorActionPreference = 'Continue'
# Candidate 21, second cut (the Checks row reads look): the package into c21b\package (as candidate 18's second cut, c18\package2.ps1: scripts/package-desktop.ps1,
# --release --locked inside), log c21\package.log. One target folder for the package and the suites: c20\target (kept from candidate 20).
# A repeat (after another merge) moves the earlier package aside to package-prev first; nothing else is touched.
$S = 'C:\strehl-scratch\impl\integration\c21b'
while (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { Start-Sleep -Seconds 30 }
if (Test-Path -LiteralPath "$S\package") {
    if (Test-Path -LiteralPath "$S\package-prev") { Remove-Item -LiteralPath "$S\package-prev" -Recurse -Force }
    Rename-Item -LiteralPath "$S\package" -NewName 'package-prev'
}
$idle = powershell -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\root\idle.ps1
$jobs = if ($idle -match 'idle_s=([\d,]+) wow=0' -and [int]($Matches[1] -replace ',', '') -ge 300) { '8' } else { '4' }
"idle: $idle -> CARGO_BUILD_JOBS=$jobs ($(Get-Date -Format s)); head $(git -C C:\strehl-scratch\impl\wt\integration rev-parse HEAD)" | Out-File "$S\package.log"
Get-ChildItem Env: | Where-Object { $_.Name -like 'STREHL_*' } | ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" }
$env:CARGO_BUILD_JOBS = $jobs
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_PROFILE_TEST_DEBUG = 'line-tables-only'
$env:NASM = 'C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
$env:PATH = 'C:\Users\chris\AppData\Local\bin\NASM;' + $env:PATH
Set-Location C:\strehl-scratch\impl\wt\integration
& pwsh -NoProfile -File scripts\package-desktop.ps1 -Destination "$S\package" -TargetDirectory "C:\strehl-scratch\impl\integration\c20\target" *>> "$S\package.log"
"package exit $LASTEXITCODE ($(Get-Date -Format s))" | Out-File -Append "$S\package.log"
