param([string]$tag)
# Lane qf-huekeep: release build of the export example and the lib test binary from the worktree,
# into a target folder of its own per tag (base, head). Copies both binaries to bin\<tag>-*.exe.
$ErrorActionPreference = 'Continue'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present; not building'; exit 3 }
$wt = 'C:\strehl-scratch\impl\wt\qf-huekeep'
$s = 'C:\strehl-scratch\impl\qf-huekeep'
$env:CARGO_BUILD_JOBS = '4'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_TARGET_DIR = "$s\target-$tag"
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
Set-Location $wt
$log = "$s\logs\build-$tag.log"
"tree: $wt at $(git -C $wt rev-parse HEAD); status:" | Out-File -Encoding utf8 $log
git -C $wt status --short | Out-File -Append -Encoding utf8 $log
cmd /c "cargo build --locked --release -p strehl-edit --example qf-huekeep-export 2>&1" | Out-File -Append -Encoding utf8 $log
$e1 = $LASTEXITCODE
"example exit $e1" | Add-Content $log
cmd /c "cargo test --locked --release -p strehl-edit --lib --no-run 2>&1" | Out-File -Append -Encoding utf8 $log
$e2 = $LASTEXITCODE
"test build exit $e2" | Add-Content $log
Copy-Item "$s\target-$tag\release\examples\qf-huekeep-export.exe" "$s\bin\$tag-export.exe" -Force
$t = Select-String -Path $log -Pattern 'Executable unittests src.lib.rs \((.*)\)' | Select-Object -Last 1
if ($t) {
  $p = $t.Matches[0].Groups[1].Value
  if (-not [System.IO.Path]::IsPathRooted($p)) { $p = Join-Path $wt $p }
  Copy-Item $p "$s\bin\$tag-tests.exe" -Force
  "tests binary: $p" | Add-Content $log
}
$c = (Select-String -Path $log -Pattern 'Compiling strehl-edit').Count
"example exit $e1; test build exit $e2; 'Compiling strehl-edit' lines: $c"
