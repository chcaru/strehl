param([string]$mode)
# Review qf-review-huekeep: cargo test -p strehl-edit with STREHL_HDR_SHOULDER unset or set.
$ErrorActionPreference = 'Continue'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present; not testing'; exit 3 }
$wt = 'C:\strehl-scratch\impl\wt\qf-review-huekeep'
$s = 'C:\strehl-scratch\impl\qf-review-huekeep'
$env:CARGO_BUILD_JOBS = '4'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_TARGET_DIR = "$s\target-test"
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
if ($mode -eq 'unset') { Remove-Item Env:STREHL_HDR_SHOULDER -ErrorAction SilentlyContinue } else { $env:STREHL_HDR_SHOULDER = $mode }
Set-Location $wt
$log = "$s\logs\test-$mode.log"
"tree $(git -C $wt rev-parse HEAD); STREHL_HDR_SHOULDER='$env:STREHL_HDR_SHOULDER'" | Out-File -Encoding utf8 $log
cmd /c "cargo test --locked -p strehl-edit --no-fail-fast 2>&1" | Out-File -Append -Encoding utf8 $log
$e = $LASTEXITCODE
"exit $e" | Add-Content $log
$c = (Select-String -Path $log -Pattern 'Compiling strehl-edit').Count
"$mode exit $e; Compiling strehl-edit lines $c"
