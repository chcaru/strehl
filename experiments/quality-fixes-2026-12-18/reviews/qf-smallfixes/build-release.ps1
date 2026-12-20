$ErrorActionPreference = 'Continue'
Set-Location C:\strehl-scratch\impl\wt\qf-review-smallfixes
$env:CARGO_TARGET_DIR = 'C:\strehl-scratch\impl\wt\qf-smallfixes\target'
$env:STREHL_BUILD_ID = 'qf-review-smallfixes-0e2463b24'
$log = 'C:\strehl-scratch\impl\qf-review-smallfixes\b1-release.log'
cargo build --locked --release --jobs 6 -p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui *> $log
$code = $LASTEXITCODE
Add-Content $log "EXIT $code"
