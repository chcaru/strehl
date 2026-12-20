# Lane qf-huekeep: the crate's checks. Tests with the switch unset, `hue` and `hue-lum`; clippy; fmt;
# check of the crates that use strehl-edit. Exit codes to logs\checks-summary.txt.
$ErrorActionPreference = 'Continue'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present'; exit 3 }
$s = 'C:\strehl-scratch\impl\qf-huekeep'
Set-Location C:\strehl-scratch\impl\wt\qf-huekeep
$env:CARGO_BUILD_JOBS = '4'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_TARGET_DIR = "$s\target-test"
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
$sum = "$s\logs\checks-summary.txt"
"head $(git rev-parse HEAD); status: $(git status --short)" | Out-File -Encoding utf8 $sum
function Invoke-Check([string]$name, [string]$cmd, [string]$switch) {
  if ($switch) { $env:STREHL_HDR_SHOULDER = $switch } else { Remove-Item Env:STREHL_HDR_SHOULDER -ErrorAction SilentlyContinue }
  $log = "$s\logs\check-$name.log"
  cmd /c "$cmd 2>&1" | Out-File -Encoding utf8 $log
  $e = $LASTEXITCODE
  $c = (Select-String -Path $log -Pattern '^\s*(Compiling|Checking) strehl-edit').Count
  $f = (Select-String -Path $log -Pattern '^test .* FAILED$|^---- ').Count
  "$name (switch '$switch'): exit $e; strehl-edit compiled/checked lines $c; failure lines $f" | Add-Content $sum
}
Invoke-Check 'test-unset' 'cargo test --locked -p strehl-edit --no-fail-fast' ''
Invoke-Check 'test-hue' 'cargo test --locked -p strehl-edit --no-fail-fast' 'hue'
Invoke-Check 'test-hue-lum' 'cargo test --locked -p strehl-edit --no-fail-fast' 'hue-lum'
Invoke-Check 'clippy' 'cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings' ''
Invoke-Check 'fmt' 'cargo fmt -p strehl-edit -- --check' ''
Invoke-Check 'check-ui' 'cargo check --locked -p strehl-ui --all-targets' ''
Invoke-Check 'check-cli' 'cargo check --locked -p strehl-cli --lib --bins --tests' ''
Get-Content $sum
