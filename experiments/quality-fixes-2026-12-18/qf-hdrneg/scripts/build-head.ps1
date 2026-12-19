param([string]$tag = 'head')
$ErrorActionPreference = 'Continue'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present; not building'; exit 3 }
$env:CARGO_BUILD_JOBS = '4'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
Set-Location C:\strehl-scratch\impl\wt\qf-hdrneg
$log = "C:\strehl-scratch\impl\qf-hdrneg\logs\build-$tag.log"
cargo build --locked --release -p strehl-edit --example qf-hdrneg-export *> $log
$e1 = $LASTEXITCODE
"example exit $e1" | Add-Content $log
cargo test --locked --release -p strehl-edit --lib --no-run *> "$log.tests"
$e2 = $LASTEXITCODE
"test build exit $e2" | Add-Content "$log.tests"
"example exit $e1; test build exit $e2"
