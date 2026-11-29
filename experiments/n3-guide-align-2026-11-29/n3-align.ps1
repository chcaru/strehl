# One `strehl align` arm for N3, with every STREHL_* variable cleared first.
# Writes <Out>\warpmap.txt and <Out>\log.txt (stdout and stderr); the cache
# (and the verified-archive store) goes to <Out>\cache. Nothing is written
# under the capture.
#
#   .\n3-align.ps1 -Bin <strehl.exe> -Stack <capture> -Out <dir> -Vars @{ STREHL_GUIDE_ALIGN = 'on' }
param(
    [Parameter(Mandatory)] [string] $Bin,
    [Parameter(Mandatory)] [string] $Stack,
    [Parameter(Mandatory)] [string] $Out,
    [hashtable] $Vars = @{}
)
Get-ChildItem env: | Where-Object Name -like 'STREHL_*' | ForEach-Object { Remove-Item "env:$($_.Name)" }
$env:STREHL_PIXEL_SHIFT = 'remosaic'
$env:STREHL_CACHE_DIR = Join-Path $Out 'cache'
foreach ($k in $Vars.Keys) { Set-Item "env:$k" $Vars[$k] }
New-Item -ItemType Directory -Force $Out | Out-Null
$log = Join-Path $Out 'log.txt'
"bin $Bin" | Out-File -Encoding utf8 $log
Get-ChildItem env: | Where-Object Name -like 'STREHL_*' | ForEach-Object { "env $($_.Name)=$($_.Value)" } | Out-File -Encoding utf8 -Append $log
& $Bin align $Stack --out (Join-Path $Out 'warpmap.txt') *>> $log
$code = $LASTEXITCODE
"exit $code" | Out-File -Encoding utf8 -Append $log
Remove-Item -Recurse -Force (Join-Path $Out 'cache') -ErrorAction SilentlyContinue
"exit $code"
