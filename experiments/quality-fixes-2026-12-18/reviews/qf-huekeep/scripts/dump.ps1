param([string]$name, [string]$master, [string]$recipe, [string]$switch = 'hue', [string]$full = '')
# Review qf-review-huekeep: one qfk_dump run of my build's test binary (the lane's harness at
# 28e73f716). Heavy all-core work: waits for no quiet flag and wow=0, idle_s >= 300.
$s = 'C:\strehl-scratch\impl\qf-review-huekeep'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present'; exit 3 }
$probe = powershell -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\root\idle.ps1
if ($probe -notmatch 'wow=0') { "not idle: $probe"; exit 4 }
New-Item -ItemType Directory -Force "$s\dump" | Out-Null
$env:QFK_MASTER = $master
$env:QFK_RECIPE = $recipe
$env:QFK_OUT = "$s\dump\$name"
if ($full) { $env:QFK_FULL = '1' } else { Remove-Item Env:QFK_FULL -ErrorAction SilentlyContinue }
if ($switch) { $env:STREHL_HDR_SHOULDER = $switch } else { Remove-Item Env:STREHL_HDR_SHOULDER -ErrorAction SilentlyContinue }
$env:RAYON_NUM_THREADS = '8'
Set-Location "$s\dump"
$log = "$s\logs\dump-$name.log"
"probe: $probe; switch: '$switch'; full '$full'" | Out-File -Encoding utf8 $log
& "$s\bin\head-tests.exe" qfk_dump --ignored --nocapture --test-threads=1 *>> $log
$e = $LASTEXITCODE
"exit $e" | Add-Content $log
"$name exit $e"
