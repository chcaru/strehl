$ErrorActionPreference = 'Continue'
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
Set-Location C:\strehl-scratch\impl\qf-review-smallfixes\base-wt
$env:CARGO_TARGET_DIR = 'C:\strehl-scratch\impl\qf-review-smallfixes\target-base'
$log = 'C:\strehl-scratch\impl\qf-review-smallfixes\t1-base-q65.log'
cargo test --locked --jobs 6 -p strehl-edit --lib a_held_empty_slot_is_never_forgotten -- --test-threads 6 *> $log
$code = $LASTEXITCODE
Add-Content $log "EXIT $code"
