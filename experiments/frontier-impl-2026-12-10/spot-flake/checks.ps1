. C:\strehl-scratch\impl\spot-flake\env.ps1
$out = 'C:\strehl-scratch\impl\spot-flake\checks.txt'
function Wait-Quiet { while (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { Start-Sleep -Seconds 60 } }
"checks start $(Get-Date -Format s) head $(git rev-parse --short HEAD)" | Out-File -Encoding utf8 $out
Wait-Quiet
cargo fmt -p strehl-ui -- --check *> C:\strehl-scratch\impl\spot-flake\fmt.log
"fmt exit $LASTEXITCODE" | Out-File -Append -Encoding utf8 $out
Wait-Quiet
cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings *> C:\strehl-scratch\impl\spot-flake\clippy.log
$c = $LASTEXITCODE
$checking = [bool](Select-String -Path C:\strehl-scratch\impl\spot-flake\clippy.log -Pattern 'Checking strehl-ui' -Quiet)
"clippy exit $c checking=$checking" | Out-File -Append -Encoding utf8 $out
Wait-Quiet
powershell -NoProfile -File C:\strehl-scratch\impl\spot-flake\loop-test.ps1 -N 30 -Tag final-one
"one-test loop done $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 $out
for ($i = 1; $i -le 5; $i++) {
    Wait-Quiet
    $log = "C:\strehl-scratch\impl\spot-flake\suite-$i.log"
    cargo test --locked -p strehl-ui *> $log
    $code = $LASTEXITCODE
    $res = (Select-String -Path $log -Pattern 'test result:' | ForEach-Object Line) -join ' || '
    $comp = [bool](Select-String -Path $log -Pattern 'Compiling strehl-ui' -Quiet)
    $failed = (Select-String -Path $log -Pattern '^test .* FAILED$|^    [a-z_:]+$' | ForEach-Object Line) -join ' ; '
    "suite $i exit $code compiled=$comp $res failed: $failed $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 $out
}
"checks end $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 $out
