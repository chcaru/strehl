param([string]$wt, [string]$tag)
$ErrorActionPreference = 'Continue'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present; not building'; exit 3 }
$env:CARGO_BUILD_JOBS = '4'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_TARGET_DIR = 'C:\strehl-scratch\impl\qf-review-hdrneg\target-'+$tag
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
Set-Location $wt
$log = "C:\strehl-scratch\impl\qf-review-hdrneg\logs\build2-$tag.log"
"tree: $wt" | Out-File -Encoding utf8 $log
cmd /c "cargo build --locked --release -p strehl-edit --example qrv-export 2>&1" | Out-File -Append -Encoding utf8 $log
$e1 = $LASTEXITCODE
"example exit $e1" | Add-Content $log
cmd /c "cargo test --locked --release -p strehl-edit --lib --no-run 2>&1" | Out-File -Append -Encoding utf8 $log
$e2 = $LASTEXITCODE
"test build exit $e2" | Add-Content $log
$bin = 'C:\strehl-scratch\impl\qf-review-hdrneg\bin'
Copy-Item "C:\strehl-scratch\impl\qf-review-hdrneg\target-$tag\release\examples\qrv-export.exe" "$bin\$tag-export.exe"
$t = Select-String -Path $log -Pattern 'Executable unittests src.lib.rs \((.*)\)' | Select-Object -Last 1
if ($t) {
  $p = $t.Matches[0].Groups[1].Value
  if (-not [System.IO.Path]::IsPathRooted($p)) { $p = Join-Path $wt $p }
  Copy-Item $p "$bin\$tag-tests.exe"
  "tests binary: $p" | Add-Content $log
}
"example exit $e1; test build exit $e2"
