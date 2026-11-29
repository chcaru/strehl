# Q2 rotation arms: one `strehl align` per stack per arm, each into its own
# --out sidecar and its own STREHL_CACHE_DIR. Corpora are read only.
param(
    [string[]]$Stacks = @('stack-1795713444768-14989', 'stack-1795860804269-14989'),
    [string[]]$Arms = @('free', 'zero', 'linear', 'drift30', 'drift1000', 'drift100000')
)
$ErrorActionPreference = 'Stop'
$exe = 'C:\dev\blog\death-of-software\projects\strehl\target\release\strehl.exe'
$root = 'C:\strehl-scratch\q2\runs'
foreach ($stack in $Stacks) {
    foreach ($arm in $Arms) {
        $dir = Join-Path $root "$stack\$arm"
        New-Item -ItemType Directory -Force (Join-Path $dir 'cache') | Out-Null
        Get-ChildItem Env: | Where-Object { $_.Name -like 'STREHL*' } | ForEach-Object { Remove-Item "Env:$($_.Name)" }
        $env:STREHL_PIXEL_SHIFT = 'remosaic'
        $env:STREHL_CACHE_DIR = Join-Path $dir 'cache'
        $env:STREHL_WARPMAP = Join-Path $dir 'warpmap.txt'   # not read by align; recorded for a later render
        $env:STREHL_ALIGN_EDGES_OUT = Join-Path $dir 'edges.json'
        switch ($arm) {
            'free' { }  # switch unset: the default solve
            'zero' { $env:STREHL_ALIGN_ROTATION = 'zero' }
            'linear' { $env:STREHL_ALIGN_ROTATION = 'linear' }
            'drift30' { $env:STREHL_ALIGN_ROTATION = 'drift=30' }
            'drift1000' { $env:STREHL_ALIGN_ROTATION = 'drift=1000' }
            'drift100000' { $env:STREHL_ALIGN_ROTATION = 'drift=100000' }
        }
        $envDump = Get-ChildItem Env: | Where-Object { $_.Name -like 'STREHL*' } | ForEach-Object { "$($_.Name)=$($_.Value)" }
        $envDump | Set-Content -Encoding utf8 (Join-Path $dir 'env.txt')
        & $exe align "D:\StrehlCaptures\$stack" --out (Join-Path $dir 'warpmap.txt') *> (Join-Path $dir 'log.txt')
        $code = $LASTEXITCODE
        "exit=$code" | Add-Content -Encoding utf8 (Join-Path $dir 'log.txt')
        "$stack $arm exit=$code"
    }
}
Get-ChildItem Env: | Where-Object { $_.Name -like 'STREHL*' } | ForEach-Object { Remove-Item "Env:$($_.Name)" }
