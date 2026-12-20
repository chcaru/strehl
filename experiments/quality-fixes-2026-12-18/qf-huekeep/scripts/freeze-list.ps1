param([string[]]$arms = @('unset', 'hue', 'hue-lum'), [string]$tag = '')
# Lane qf-huekeep, P6: run the temporary listing copy of export-freeze with the switch unset, `hue`
# and `hue-lum`. Logs to logs\freeze-list-<arm>.log.
$ErrorActionPreference = 'Continue'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present'; exit 3 }
$s = 'C:\strehl-scratch\impl\qf-huekeep'
Set-Location C:\strehl-scratch\impl\wt\qf-huekeep
$env:CARGO_BUILD_JOBS = '4'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_TARGET_DIR = "$s\target-test"
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
foreach ($arm in $arms) {
  if ($arm -eq 'unset') { Remove-Item Env:STREHL_HDR_SHOULDER -ErrorAction SilentlyContinue } else { $env:STREHL_HDR_SHOULDER = $arm }
  $log = "$s\logs\freeze-list-$arm$tag.log"
  cmd /c "cargo test --locked -p strehl-edit --test qf-huekeep-freeze-list -- --nocapture --test-threads=1 2>&1" | Out-File -Encoding utf8 $log
  $e = $LASTEXITCODE
  $c = (Select-String -Path $log -Pattern '^\s*Compiling strehl-edit').Count
  $d = (Select-String -Path $log -Pattern 'QFK-FREEZE cases').Line
  "$arm : exit $e; Compiling strehl-edit lines $c; $d"
}
