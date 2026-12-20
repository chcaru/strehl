$ErrorActionPreference = 'Continue'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present'; exit 3 }
$s = 'C:\strehl-scratch\impl\qf-review-huekeep'
$env:CARGO_BUILD_JOBS = '4'; $env:CARGO_INCREMENTAL = '0'; $env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_TARGET_DIR = "$s\target-test"; $env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
Set-Location C:\strehl-scratch\impl\wt\qf-review-huekeep
foreach ($m in @('unset', 'hue', 'hue-lum')) {
  if ($m -eq 'unset') { Remove-Item Env:STREHL_HDR_SHOULDER -ErrorAction SilentlyContinue } else { $env:STREHL_HDR_SHOULDER = $m }
  $log = "$s\logs\freeze-$m.log"
  cmd /c "cargo test --locked -p strehl-edit --test qfr-freeze-list -- --nocapture 2>&1" | Out-File -Encoding utf8 $log
  "exit $LASTEXITCODE" | Add-Content $log
}
