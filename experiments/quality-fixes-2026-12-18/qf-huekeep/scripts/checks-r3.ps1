# Lane qf-huekeep round 3: the crate's checks after the hue-light peak cap. Tests unset (whole crate),
# the new unit test and integration test, clippy, fmt, checks of the dependent crates. Exit codes to
# logs\checks-r3-summary.txt. The listing copy of export-freeze with hue-light is run separately.
$ErrorActionPreference = 'Continue'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present'; exit 3 }
$s = 'C:\strehl-scratch\impl\qf-huekeep'
Set-Location C:\strehl-scratch\impl\wt\qf-huekeep
$env:CARGO_BUILD_JOBS = '4'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_TARGET_DIR = "$s\target-test"
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
$sum = "$s\logs\checks-r3-summary.txt"
"head $(git rev-parse HEAD); status: $(git status --short)" | Out-File -Encoding utf8 $sum
function Invoke-Check([string]$name, [string]$cmd, [string]$switch) {
  if ($switch) { $env:STREHL_HDR_SHOULDER = $switch } else { Remove-Item Env:STREHL_HDR_SHOULDER -ErrorAction SilentlyContinue }
  $log = "$s\logs\check-r3-$name.log"
  cmd /c "$cmd 2>&1" | Out-File -Encoding utf8 $log
  $e = $LASTEXITCODE
  $c = (Select-String -Path $log -Pattern '^\s*(Compiling|Checking) strehl-edit').Count
  $f = (Select-String -Path $log -Pattern '^test .* FAILED$|^---- ').Count
  $r = (Select-String -Path $log -Pattern '^test result').Count
  "$name (switch '$switch'): exit $e; strehl-edit compiled/checked lines $c; failure lines $f; result lines $r" | Add-Content $sum
}
Invoke-Check 'test-unset' 'cargo test --locked -p strehl-edit --no-fail-fast' ''
Invoke-Check 'test-light-unit' 'cargo test --locked -p strehl-edit --lib image::tests:: -- --nocapture' ''
Invoke-Check 'clippy' 'cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings' ''
Invoke-Check 'fmt' 'cargo fmt -p strehl-edit -- --check' ''
Invoke-Check 'check-ui' 'cargo check --locked -p strehl-ui --all-targets' ''
Invoke-Check 'check-cli' 'cargo check --locked -p strehl-cli --lib --bins --tests' ''
Get-Content $sum
