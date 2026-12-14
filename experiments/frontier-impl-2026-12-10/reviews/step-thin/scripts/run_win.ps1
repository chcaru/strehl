$ErrorActionPreference = 'Continue'
$s = 'C:\strehl-scratch\impl\review-step'
$exe = "$s\bin\strehl-cli.exe"
$cap = 'D:/StrehlCaptures/stack-1796516720085-650'
$env:REVIEW_BOX = '256,1984,5888,5360'
$arms = @(
    @('sWwh', '1', 'every2'),
    @('sK2wh', '2', 'every2'),
    @('sK2wa', '2', 'all')
)
foreach ($a in $arms) {
    $arm = "$s\arms\$($a[0])"
    python -I "$s\scripts\make_arm.py" $cap - 79 119 $a[1] 0 $a[2] 107 1.0
    if ($LASTEXITCODE -ne 0) { "stop: dry run says the floor would be crossed for $($a[0])"; break }
    python -I "$s\scripts\make_arm.py" $cap $arm 79 119 $a[1] 0 $a[2]
    "make_arm $($a[0]) exit $LASTEXITCODE"
    if ($LASTEXITCODE -ne 0) { break }
    Copy-Item "$arm\selection.json" "$s\logs\selection-$($a[0]).json"
    foreach ($kind in @(@('r'), @('nr', 'STREHL_OPTICAL_RESTORE=off'))) {
        $tag = "$($a[0])-$($kind[0])"
        $rest = @()
        if ($kind.Count -gt 1) { $rest = $kind[1..($kind.Count - 1)] }
        "{0} C: free {1:N1} GB" -f $tag, ((Get-PSDrive C).Free / 1GB)
        python "$s\scripts\render.py" $tag $exe $arm @rest
        "render $tag exit $LASTEXITCODE"
    }
    Remove-Item -LiteralPath $arm -Recurse -Force
    "arm $($a[0]) deleted: $(-not (Test-Path -LiteralPath $arm))"
}
