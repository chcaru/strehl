# Lane rig-night3, item 3: the PC's load, a CPU-fold render of a kept stack (day 2's B5) in a loop, until stop.flag.
param([string]$Out = 'C:\strehl-scratch\impl\rig-night3\load')
New-Item -ItemType Directory -Force $Out | Out-Null
$env:STREHL_GPU_FOLD = 'off'
$env:STREHL_RESTORE_DEVICE = 'off'
# A private cache: the owner's default cache (warp maps, the restoration store) is never touched by the load.
$env:STREHL_CACHE_DIR = "$Out\cache"
New-Item -ItemType Directory -Force "$Out\cache" | Out-Null
$cli = "$env:LOCALAPPDATA\Programs\Strehl\strehl-cli.exe"
$i = 0
while (-not (Test-Path "$Out\stop.flag")) {
    $i++
    $t0 = Get-Date
    & $cli stack 'C:\strehl-scratch\impl\rig\caps\stack-1796952361956-8919' -o "$Out\load.tif" *> "$Out\load-$i.log"
    "$i exit $LASTEXITCODE $([int]((Get-Date) - $t0).TotalSeconds) s $(Get-Date -Format HH:mm:ss)" | Add-Content "$Out\loop.txt"
}
