$ErrorActionPreference = 'Continue'
$s = 'C:\strehl-scratch\impl\review-step'
$exe = "$s\bin\strehl-cli.exe"
$cap = 'D:/StrehlCaptures/stack-1796516720085-650'
$runs = @(
    @('sW-r'),
    @('sW-nr', 'STREHL_OPTICAL_RESTORE=off'),
    @('sW-f', 'STREHL_HIGHLIGHT_FUSION=off')
)
foreach ($r in $runs) {
    $free = (Get-PSDrive C).Free / 1GB
    "{0} C: free {1:N1} GB" -f $r[0], $free
    if ($free -lt 107) { "stop: free under 107 GB"; break }
    $rest = @()
    if ($r.Count -gt 1) { $rest = $r[1..($r.Count - 1)] }
    python "$s\scripts\render.py" $r[0] $exe $cap @rest
    "render $($r[0]) exit $LASTEXITCODE"
}
