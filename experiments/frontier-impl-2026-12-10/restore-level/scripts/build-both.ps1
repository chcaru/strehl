# Lane restore-level: build the release CLI at the starting commit (2e64fa116: the lane's two edited files
# set aside by copy and checked out from HEAD) and with the lane's edits (copied back), and keep both in
# C:\strehl-scratch\impl\restore-level\bin with their hashes. No git stash (the stash list is shared).
$ErrorActionPreference = 'Continue'
$wt = 'C:\strehl-scratch\impl\wt\restore-level'
$bin = 'C:\strehl-scratch\impl\restore-level\bin'
$keep = 'C:\strehl-scratch\impl\restore-level\edits'
$log = 'C:\strehl-scratch\impl\restore-level\build.log'
$files = @('crates\strehl-cli\src\merge_cmd\optical-restore.rs', 'scripts\check-defaults.py')
New-Item -ItemType Directory -Force $bin | Out-Null
New-Item -ItemType Directory -Force $keep | Out-Null
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { "quiet.flag exists; not building" | Out-File $log; exit 4 }
$env:CARGO_BUILD_JOBS = '8'
$env:CARGO_INCREMENTAL = '0'
$env:CARGO_PROFILE_DEV_DEBUG = 'line-tables-only'
$env:CARGO_PROFILE_TEST_DEBUG = 'line-tables-only'
$env:PATH = 'C:\Users\chris\AppData\Local\bin\NASM;' + $env:PATH
Set-Location $wt
"== set lane edits aside $(Get-Date -Format s)" | Out-File $log
foreach ($f in $files) { Copy-Item -LiteralPath "$wt\$f" -Destination "$keep\$(Split-Path $f -Leaf)" -Force }
git checkout -- crates/strehl-cli/src/merge_cmd/optical-restore.rs scripts/check-defaults.py 2>&1 | Out-File -Append $log
if ($LASTEXITCODE -ne 0) { 'checkout failed' | Out-File -Append $log; exit 6 }
git status --short 2>&1 | Out-File -Append $log
git rev-parse HEAD 2>&1 | Out-File -Append $log
"== build base $(Get-Date -Format s)" | Out-File -Append $log
cargo build --locked --release -p strehl-cli 2>&1 | Out-File -Append $log
$rcBase = $LASTEXITCODE
"base exit $rcBase" | Out-File -Append $log
if ($rcBase -eq 0) { Copy-Item -LiteralPath "$wt\target\release\strehl-cli.exe" -Destination "$bin\strehl-cli-base.exe" -Force }
"== copy lane edits back $(Get-Date -Format s)" | Out-File -Append $log
foreach ($f in $files) { Copy-Item -LiteralPath "$keep\$(Split-Path $f -Leaf)" -Destination "$wt\$f" -Force }
(Get-Item "$wt\crates\strehl-cli\src\merge_cmd\optical-restore.rs").LastWriteTime = Get-Date
git status --short 2>&1 | Out-File -Append $log
"== build lane $(Get-Date -Format s)" | Out-File -Append $log
cargo build --locked --release -p strehl-cli 2>&1 | Out-File -Append $log
$rcLane = $LASTEXITCODE
"lane exit $rcLane" | Out-File -Append $log
if ($rcLane -eq 0) { Copy-Item -LiteralPath "$wt\target\release\strehl-cli.exe" -Destination "$bin\strehl-cli-level.exe" -Force }
Get-FileHash "$bin\*.exe" -Algorithm SHA256 | ForEach-Object { "$($_.Hash) $($_.Path)" } | Out-File -Append $log
"== done $(Get-Date -Format s)" | Out-File -Append $log
exit ([int]($rcBase -ne 0) + [int]($rcLane -ne 0))
