param([string]$Name)
# Build strehl release in the review worktree at below-normal priority; copy the exe to review-gate7\strehl-<Name>.exe.
while ((Test-Path C:\strehl-scratch\impl\locks\quiet.flag) -or (Get-Process -Name Wow -ErrorAction SilentlyContinue)) { Start-Sleep 30 }
$env:CARGO_BUILD_JOBS = '8'; $env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'; $env:CARGO_PROFILE_TEST_DEBUG = 'line-tables-only'
$env:PATH = "$env:PATH;$env:LOCALAPPDATA\bin\NASM"
$log = "C:\strehl-scratch\impl\review-gate7\build-$Name.log"
$p = Start-Process cargo -ArgumentList 'build','--locked','--release','-p','strehl-cli','--bin','strehl' -WorkingDirectory C:\strehl-scratch\impl\wt\review-gate -RedirectStandardError $log -NoNewWindow -PassThru
try { $p.PriorityClass = 'BelowNormal' } catch {}
$p.WaitForExit()
$rc = $p.ExitCode
Add-Content $log "exit $rc"
if ($rc -eq 0) { Copy-Item C:\strehl-scratch\impl\wt\review-gate\target\release\strehl.exe "C:\strehl-scratch\impl\review-gate7\strehl-$Name.exe" }
"exit $rc"
Select-String -Path $log -Pattern 'Compiling strehl-cli|Finished|^error' | ForEach-Object { $_.Line }
