$ErrorActionPreference = 'Continue'
# Candidate 25: the package into qf-c25\package\c25 (scripts/package-desktop.ps1, --release --locked inside), log
# qf-c25\package\package.log. A clean tree is asked for first: the package names its commit and hashes its own source copy.
$S = 'C:\strehl-scratch\impl\qf-c25'; $W = 'C:\strehl-scratch\impl\wt\qf-c25'; $log = "$S\package\package.log"
$free = [math]::Floor((Get-PSDrive C).Free / 1GB)
if ($free -lt 112) { "C: has $free GB free, under 112: not starting"; exit 9 }
if (Test-Path -LiteralPath C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag: not starting'; exit 8 }
$dirty = git -C $W status --porcelain
if ($dirty) { "tree not clean: $dirty"; exit 7 }
"free $free GB; CARGO_BUILD_JOBS=6 ($(Get-Date -Format s)); head $(git -C $W rev-parse HEAD); tree clean" | Out-File $log
Get-ChildItem Env: | Where-Object { $_.Name -like 'STREHL_*' } | ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" }
$env:CARGO_BUILD_JOBS = '6'
$env:CARGO_INCREMENTAL = '0'
$env:NASM = 'C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
$env:PATH = 'C:\Users\chris\AppData\Local\bin\NASM;' + $env:PATH
Set-Location $W
& pwsh -NoProfile -File scripts\package-desktop.ps1 -Destination "$S\package\c25" -TargetDirectory "G:\strehl-work\qf-c25\target" *>> $log
$code = $LASTEXITCODE
"package exit $code ($(Get-Date -Format s))" | Out-File -Append $log
Get-Content $log -Tail 4
exit $code
