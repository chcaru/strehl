param([string]$Delay = '0', [string]$Runs = '50', [string]$Tag = 'p', [string]$Test = 'probe_spot_flake', [string]$Extra = '')
. C:\strehl-scratch\impl\spot-flake\env.ps1
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { "quiet.flag present" ; exit 3 }
$env:PROBE_DELAY_MS = $Delay
$env:PROBE_RUNS = $Runs
$log = "C:\strehl-scratch\impl\spot-flake\$Tag.log"
$args2 = @('test', '--locked', '-p', 'strehl-ui', '--', $Test, '--exact', '--ignored', '--nocapture', '--test-threads=1')
if ($Extra -ne '') { $args2 = @('test', '--locked', '-p', 'strehl-ui', '--', $Test, '--exact', '--nocapture') }
cargo @args2 *> $log
$code = $LASTEXITCODE
"EXIT $code" | Out-File -Append $log
exit $code
