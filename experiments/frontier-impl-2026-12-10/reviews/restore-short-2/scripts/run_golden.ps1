$ErrorActionPreference = 'Continue'
$s = 'C:\strehl-scratch\impl\review-step'
$exe = "$s\bin\strehl-cli.exe"
$cap = 'D:/StrehlCaptures/stack-1796268703331-23913'
foreach ($r in @(@('gW-fr', 'STREHL_HIGHLIGHT_FUSION=off'), @('gW-fnr', 'STREHL_HIGHLIGHT_FUSION=off', 'STREHL_OPTICAL_RESTORE=off'))) {
    "{0} C: free {1:N1} GB" -f $r[0], ((Get-PSDrive C).Free / 1GB)
    python "$s\scripts\render.py" $r[0] $exe $cap $r[1..($r.Count - 1)]
    "render $($r[0]) exit $LASTEXITCODE"
}
$box = (python -I "$s\scripts\bbox.py" "$s\out\gW-fr\master.npy").Split(' ')[0]
"box $box"
foreach ($t in 'gW-fr', 'gW-fnr') { python -I "$s\scripts\cropbox.py" "$s\out\$t" $box }
$env:REVIEW_BOX = $box
$arm = "$s\arms\gK2"
python -I "$s\scripts\make_arm.py" $cap - 1 182 2 0 none 107 2.0
if ($LASTEXITCODE -ne 0) { "stop: floor"; exit 3 }
python -I "$s\scripts\make_arm.py" $cap $arm 1 182 2 0 none
"make_arm exit $LASTEXITCODE"
foreach ($r in @(@('gK2-fr', 'STREHL_HIGHLIGHT_FUSION=off'), @('gK2-fnr', 'STREHL_HIGHLIGHT_FUSION=off', 'STREHL_OPTICAL_RESTORE=off'))) {
    "{0} C: free {1:N1} GB" -f $r[0], ((Get-PSDrive C).Free / 1GB)
    python "$s\scripts\render.py" $r[0] $exe $arm $r[1..($r.Count - 1)]
    "render $($r[0]) exit $LASTEXITCODE"
}
Remove-Item -LiteralPath $arm -Recurse -Force
"arm deleted: $(-not (Test-Path -LiteralPath $arm))"
