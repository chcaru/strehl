# Non-perturbation: (a) switch unset, no edge report; (b) STREHL_ALIGN_ROTATION=free
# with the report. Both sidecars must equal the free arm's byte for byte.
$exe = 'C:\dev\blog\death-of-software\projects\strehl\target\release\strehl.exe'
$stack = 'stack-1795713444768-14989'
foreach ($case in 'unset-noreport', 'explicit-free') {
    $dir = "C:\strehl-scratch\q2\nonperturb\$case"
    New-Item -ItemType Directory -Force "$dir\cache" | Out-Null
    Get-ChildItem Env: | Where-Object { $_.Name -like 'STREHL*' } | ForEach-Object { Remove-Item "Env:$($_.Name)" }
    $env:STREHL_PIXEL_SHIFT = 'remosaic'
    $env:STREHL_CACHE_DIR = "$dir\cache"
    if ($case -eq 'explicit-free') {
        $env:STREHL_ALIGN_ROTATION = 'free'
        $env:STREHL_ALIGN_EDGES_OUT = "$dir\edges.json"
    }
    & $exe align "D:\StrehlCaptures\$stack" --out "$dir\warpmap.txt" *> "$dir\log.txt"
    "$case exit=$LASTEXITCODE"
}
Get-ChildItem Env: | Where-Object { $_.Name -like 'STREHL*' } | ForEach-Object { Remove-Item "Env:$($_.Name)" }
Get-FileHash "C:\strehl-scratch\q2\runs\$stack\free\warpmap.txt", 'C:\strehl-scratch\q2\nonperturb\unset-noreport\warpmap.txt', 'C:\strehl-scratch\q2\nonperturb\explicit-free\warpmap.txt' | Format-Table Hash, Path -AutoSize
