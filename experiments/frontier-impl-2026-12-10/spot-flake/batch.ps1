$t = 'C:\strehl-scratch\impl\spot-flake\trial.py'
$w = 'C:\strehl-scratch\impl\spot-flake\real\lib'
$plan = @(
    @('attach', 0, 'a01'), @('attach', 24, 'a02'), @('attach', 0, 'a03'), @('attach', 24, 'a04'),
    @('attach', 0, 'a05'), @('attach', 24, 'a06'), @('attach', 0, 'a07'), @('attach', 24, 'a08'),
    @('attach', 0, 'a09'), @('attach', 24, 'a10'), @('product', 24, 'p03'), @('product', 24, 'p04')
)
foreach ($p in $plan) {
    while (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { Start-Sleep -Seconds 60 }
    python -I $t $w $p[0] $p[1] $p[2] *> "C:\strehl-scratch\impl\spot-flake\real\$($p[2]).log"
    "trial $($p[2]) mode $($p[0]) load $($p[1]) exit $LASTEXITCODE $(Get-Date -Format s)"
}
