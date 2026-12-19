param([string]$tag = 'checks')
$ErrorActionPreference = 'Continue'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present; not running'; exit 3 }
$env:CARGO_BUILD_JOBS = '4'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
Remove-Item Env:\STREHL_HDR_CURVE_NEGATIVE -ErrorAction SilentlyContinue
Set-Location C:\strehl-scratch\impl\wt\qf-hdrneg
$dir = 'C:\strehl-scratch\impl\qf-hdrneg\logs'
$r = @()
cargo test --locked -p strehl-edit *> "$dir\$tag-test-strehl-edit.log"
$r += "test strehl-edit exit $LASTEXITCODE"
cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings *> "$dir\$tag-clippy-strehl-edit.log"
$r += "clippy strehl-edit exit $LASTEXITCODE"
cargo fmt -p strehl-edit -- --check *> "$dir\$tag-fmt-strehl-edit.log"
$r += "fmt strehl-edit exit $LASTEXITCODE"
cargo check --locked -p strehl-ui --all-targets *> "$dir\$tag-check-ui.log"; $r += "check strehl-ui exit $LASTEXITCODE"; cargo check --locked -p strehl-cli --lib --bins --tests *> "$dir\$tag-check-ui-cli.log"
$r += "check strehl-ui strehl-cli exit $LASTEXITCODE"
$r | Set-Content "$dir\$tag-summary.txt"
$r
