$ErrorActionPreference = 'Continue'
# Candidate 24's source, built again from a folder of this lane with its own rebuild script: is the difference the code or the build?
$S = 'C:\strehl-scratch\impl\qf-c25'; $log = "$S\rebuilt24\build.log"
Get-ChildItem Env: | Where-Object { $_.Name -like 'STREHL_*' } | ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" }
$env:CARGO_BUILD_JOBS = '6'
$env:CARGO_INCREMENTAL = '0'
$env:NASM = 'C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
$env:PATH = 'C:\Users\chris\AppData\Local\bin\NASM;' + $env:PATH
Set-Location "$S\rebuilt24\source"
"start $(Get-Date -Format s)" | Out-File $log
& pwsh -NoProfile -File scripts\rebuild-desktop.ps1 -TargetDirectory 'G:\strehl-work\qf-c25\target' *>> $log
$code = $LASTEXITCODE
"exit $code ($(Get-Date -Format s))" | Out-File -Append $log
if ($code -eq 0) { Copy-Item 'G:\strehl-work\qf-c25\target\release\strehl.exe' "$S\rebuilt24\strehl-cli.exe" }
exit $code
