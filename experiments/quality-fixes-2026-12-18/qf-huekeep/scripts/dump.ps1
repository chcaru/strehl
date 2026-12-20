param([string]$tag, [string]$name, [string]$master, [string]$recipe, [string]$switch = '')
# Lane qf-huekeep: one qfk_dump run of the <tag> test binary. Heavy all-core work: waits for no
# quiet flag and wow=0 (the caller checks idle). Writes dump\<name>.* and logs\dump-<name>.log.
$s = 'C:\strehl-scratch\impl\qf-huekeep'
if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present'; exit 3 }
$probe = powershell -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\root\idle.ps1
if ($probe -notmatch 'wow=0') { "not idle: $probe"; exit 4 }
New-Item -ItemType Directory -Force "$s\dump" | Out-Null
$env:QFK_MASTER = $master
$env:QFK_RECIPE = $recipe
$env:QFK_OUT = "$s\dump\$name"
if ($switch) { $env:STREHL_HDR_SHOULDER = $switch } else { Remove-Item Env:STREHL_HDR_SHOULDER -ErrorAction SilentlyContinue }
Set-Location "$s\dump"
$log = "$s\logs\dump-$name.log"
"probe: $probe; switch: '$switch'; binary $tag-tests.exe" | Out-File -Encoding utf8 $log
& "$s\bin\$tag-tests.exe" qfk_dump --ignored --nocapture --test-threads=1 *>> $log
$e = $LASTEXITCODE
"exit $e" | Add-Content $log
"$name exit $e"
