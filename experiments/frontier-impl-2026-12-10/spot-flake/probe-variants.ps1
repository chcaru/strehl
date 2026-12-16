$p = 'C:\strehl-scratch\impl\spot-flake\probe.ps1'
$t = 'app::activities::tests::probe_spot_flake'
$env:PROBE_DOTS_DIFFER = '1'
powershell -NoProfile -File $p -Delay 300 -Runs 30 -Tag probe-dots-d300 -Test $t
"dots-d300 exit $LASTEXITCODE"
Remove-Item Env:\PROBE_DOTS_DIFFER
$env:PROBE_FIXED = '1'
powershell -NoProfile -File $p -Delay 300 -Runs 30 -Tag probe-fixed-d300 -Test $t
"fixed-d300 exit $LASTEXITCODE"
powershell -NoProfile -File $p -Delay 0 -Runs 100 -Tag probe-fixed-d0 -Test $t
"fixed-d0 exit $LASTEXITCODE"
Remove-Item Env:\PROBE_FIXED
foreach ($tag in 'probe-dots-d300', 'probe-fixed-d300', 'probe-fixed-d0') {
    Select-String -Path "C:\strehl-scratch\impl\spot-flake\$tag.log" -Pattern '^PROBE|EXIT|test result|panicked|Compiling strehl-ui' | ForEach-Object { "${tag}: $($_.Line)" }
}
