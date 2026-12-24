$ErrorActionPreference = 'Continue'
# Candidate 26: the package into qf-c26\package\c26 (scripts/package-desktop.ps1, --release --locked inside), log
# qf-c26\package\package.log. A clean tree is asked for first: the package names its commit and hashes its own source copy.
$S = 'C:\strehl-scratch\impl\qf-c26'; $W = 'C:\strehl-scratch\impl\wt\qf-c26'; $log = "$S\package\package.log"
$free = [math]::Floor((Get-PSDrive C).Free / 1GB)
if ($free -lt 104) { "C: has $free GB free, under 104: not starting"; exit 9 }
if (Test-Path -LiteralPath C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag: not starting'; exit 8 }
$dirty = git -C $W status --porcelain
if ($dirty) { "tree not clean: $dirty"; exit 7 }
"free $free GB; CARGO_BUILD_JOBS=6 ($(Get-Date -Format s)); head $(git -C $W rev-parse HEAD); tree clean" | Out-File $log
Get-ChildItem Env: | Where-Object { $_.Name -like 'STREHL_*' } | ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" }
$env:CARGO_BUILD_JOBS = '6'
$env:CARGO_INCREMENTAL = '0'
$env:NASM = '<nasm folder>\nasm.exe'
$env:PATH = '<nasm folder>;' + $env:PATH
Set-Location $W
& pwsh -NoProfile -File scripts\package-desktop.ps1 -Destination "$S\package\c26" -TargetDirectory "G:\strehl-work\qf-c26\target" *>> $log
$code = $LASTEXITCODE
"package exit $code ($(Get-Date -Format s))" | Out-File -Append $log
Get-Content $log -Tail 4
exit $code
