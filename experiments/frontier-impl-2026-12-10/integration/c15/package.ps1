$ErrorActionPreference = 'Continue'
$env:CARGO_BUILD_JOBS = '8'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_PROFILE_TEST_DEBUG = 'line-tables-only'
$env:NASM = 'C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
$env:PATH = 'C:\Users\chris\AppData\Local\bin\NASM;' + $env:PATH
Set-Location C:\strehl-scratch\impl\wt\integration
& pwsh -NoProfile -File scripts\package-desktop.ps1 -Destination C:\strehl-scratch\impl\integration\c15\package -TargetDirectory C:\strehl-scratch\impl\integration\c15\target-ui *> C:\strehl-scratch\impl\integration\c15\package.log
"package exit $LASTEXITCODE" | Out-File -Append C:\strehl-scratch\impl\integration\c15\package.log
