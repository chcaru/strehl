# Lane restore-level: the crate's tests, clippy and fmt, each exit code captured before any filter.
$ErrorActionPreference = 'Continue'
$wt = 'C:\strehl-scratch\impl\wt\restore-level'
$out = 'C:\strehl-scratch\impl\restore-level\checks'
New-Item -ItemType Directory -Force $out | Out-Null
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { "quiet.flag exists" | Out-File "$out\summary.txt"; exit 4 }
$env:CARGO_BUILD_JOBS = '8'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_PROFILE_TEST_DEBUG = 'line-tables-only'
$env:PATH = 'C:\Users\chris\AppData\Local\bin\NASM;' + $env:PATH
Set-Location $wt
cargo test --locked -p strehl-cli 2>&1 | Out-File "$out\test.log"
$t = $LASTEXITCODE
cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings 2>&1 | Out-File "$out\clippy.log"
$c = $LASTEXITCODE
cargo fmt -p strehl-cli -- --check 2>&1 | Out-File "$out\fmt.log"
$f = $LASTEXITCODE
rustfmt --edition 2024 --check crates\strehl-cli\src\merge_cmd\optical-restore.rs 2>&1 | Out-File "$out\fmt-file.log"
$ff = $LASTEXITCODE
"test $t clippy $c fmt-crate $f fmt-file $ff" | Out-File "$out\summary.txt"
