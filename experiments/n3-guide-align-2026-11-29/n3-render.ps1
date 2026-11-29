# Full-stack renders for N3, holding the shared render lock for all of them,
# with every STREHL_* variable cleared before each. -Jobs is a list of
# @{ Out = '<dir>'; Vars = @{ ... } }; each writes <Out>\render.tif and
# <Out>\log.txt, with its cache in <Out>\cache (a warp map named by
# STREHL_WARPMAP is read, never written).
#
#   .\n3-render.ps1 -Bin <strehl.exe> -Stack <capture> -Jobs @(@{ Out = 'a' }, @{ Out = 'b'; Vars = @{ STREHL_GUIDE_ALIGN = 'on' } })
param(
    [Parameter(Mandatory)] [string] $Bin,
    [Parameter(Mandatory)] [string] $Stack,
    [Parameter(Mandatory)] [object[]] $Jobs
)
$lock = 'C:\strehl-scratch\render.lock'
while ($true) {
    try {
        New-Item -ItemType Directory $lock -ErrorAction Stop | Out-Null
        'n3 (guide frames as an alignment anchor)' | Out-File (Join-Path $lock 'owner.txt')
        break
    } catch {
        $item = Get-Item $lock -ErrorAction SilentlyContinue
        if ($item -and ((Get-Date) - $item.CreationTime).TotalMinutes -gt 45) {
            Remove-Item -Recurse -Force $lock -ErrorAction SilentlyContinue
            continue
        }
        Start-Sleep -Milliseconds 100
    }
}
try {
    foreach ($job in $Jobs) {
        $Out = $job.Out
        Get-ChildItem env: | Where-Object Name -like 'STREHL_*' | ForEach-Object { Remove-Item "env:$($_.Name)" }
        $env:STREHL_PIXEL_SHIFT = 'remosaic'
        $env:STREHL_CACHE_DIR = Join-Path $Out 'cache'
        if ($job.Vars) { foreach ($k in $job.Vars.Keys) { Set-Item "env:$k" $job.Vars[$k] } }
        New-Item -ItemType Directory -Force $Out | Out-Null
        $log = Join-Path $Out 'log.txt'
        "bin $Bin" | Out-File -Encoding utf8 $log
        Get-ChildItem env: | Where-Object Name -like 'STREHL_*' | ForEach-Object { "env $($_.Name)=$($_.Value)" } | Out-File -Encoding utf8 -Append $log
        & $Bin stack $Stack --srgb --out (Join-Path $Out 'render.tif') *>> $log
        $code = $LASTEXITCODE
        "exit $code" | Out-File -Encoding utf8 -Append $log
        "$Out exit $code"
    }
} finally {
    Remove-Item -Recurse -Force $lock -ErrorAction SilentlyContinue
}
