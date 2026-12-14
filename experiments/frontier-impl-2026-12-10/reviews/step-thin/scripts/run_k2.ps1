$ErrorActionPreference = 'Continue'
$s = 'C:\strehl-scratch\impl\review-step'
$exe = "$s\bin\strehl-cli.exe"
$cap = 'D:/StrehlCaptures/stack-1796516720085-650'
$arm = "$s\arms\sK2h"
$env:REVIEW_BOX = '256,1984,5888,5360'
python -I "$s\scripts\make_arm.py" $cap - 1 135 2 0 every2 107 1.5
if ($LASTEXITCODE -ne 0) { "stop: dry run says the floor would be crossed ($LASTEXITCODE)"; exit 3 }
python -I "$s\scripts\make_arm.py" $cap $arm 1 135 2 0 every2
"make_arm exit $LASTEXITCODE"
if ($LASTEXITCODE -ne 0) { exit 4 }
Copy-Item "$arm\selection.json" "$s\logs\selection-sK2h.json"
$runs = @(
    @('sK2h-r'),
    @('sK2h-nr', 'STREHL_OPTICAL_RESTORE=off'),
    @('sK2h-f', 'STREHL_HIGHLIGHT_FUSION=off')
)
foreach ($r in $runs) {
    $free = (Get-PSDrive C).Free / 1GB
    "{0} C: free {1:N1} GB" -f $r[0], $free
    if ($free -lt 106) { "stop: free under 106 GB"; break }
    $rest = @()
    if ($r.Count -gt 1) { $rest = $r[1..($r.Count - 1)] }
    python "$s\scripts\render.py" $r[0] $exe $arm @rest
    "render $($r[0]) exit $LASTEXITCODE"
}
Remove-Item -LiteralPath $arm -Recurse -Force
"arm deleted: $(-not (Test-Path -LiteralPath $arm))"
