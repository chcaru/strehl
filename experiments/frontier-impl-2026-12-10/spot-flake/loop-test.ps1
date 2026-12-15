param([int]$N = 30, [string]$Tag = 'loop', [string]$Delay = '')
. C:\strehl-scratch\impl\spot-flake\env.ps1
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { "quiet.flag present"; exit 3 }
if ($Delay -ne '') { $env:PROBE_TEST_DELAY_MS = $Delay } else { Remove-Item Env:\PROBE_TEST_DELAY_MS -ErrorAction SilentlyContinue }
$name = 'app::activities::tests::a_queued_start_across_a_restart_keeps_the_photographs_edits_and_dots'
$out = "C:\strehl-scratch\impl\spot-flake\$Tag.txt"
"loop $Tag N=$N delay='$Delay' start $(Get-Date -Format s)" | Out-File -Encoding utf8 $out
$codes = @()
for ($i = 1; $i -le $N; $i++) {
    $log = "C:\strehl-scratch\impl\spot-flake\$Tag-$i.log"
    cargo test --locked -p strehl-ui -- $name --exact *> $log
    $code = $LASTEXITCODE
    $codes += $code
    $res = (Select-String -Path $log -Pattern 'test result:' | Select-Object -Last 1).Line
    $comp = [bool](Select-String -Path $log -Pattern 'Compiling strehl-ui' -Quiet)
    "run $i exit $code compiled=$comp $res" | Out-File -Append -Encoding utf8 $out
    if ($code -eq 0) { Remove-Item -LiteralPath $log }
}
"exit codes: $($codes -join ' ')" | Out-File -Append -Encoding utf8 $out
"nonzero: $(($codes | Where-Object { $_ -ne 0 }).Count) of $N; end $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 $out
