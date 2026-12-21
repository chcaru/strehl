# Review qf-smallfixes: build (not run) the strehl-cli and strehl-ui test binaries of head, outside the lock.
$ErrorActionPreference = 'Continue'
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
Set-Location C:\strehl-scratch\impl\wt\qf-review-smallfixes
$env:CARGO_TARGET_DIR = 'C:\strehl-scratch\impl\wt\qf-smallfixes\target'
$S = 'C:\strehl-scratch\impl\qf-review-smallfixes'
cargo test --locked --jobs 6 -p strehl-cli --lib --no-run *> "$S\b3-cli-tests.log"
Add-Content "$S\b3-cli-tests.log" "EXIT $LASTEXITCODE"
cargo test --locked --jobs 6 -p strehl-ui --bin strehl-ui --no-run *> "$S\b3-ui-tests.log"
Add-Content "$S\b3-ui-tests.log" "EXIT $LASTEXITCODE"
