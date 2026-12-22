#!/bin/bash
# The whole night on the stand-in: opening, a pass, a fault in a pass with its recovery, the restore; then a second world
# where the driver is killed in a pass and the dead-man ends it. Takes the render queue's lock for its desktops.
#   bash rehearse.sh        needs target/debug's host built with stand-in-four-shots.patch
cd "$(dirname "$0")" || exit 1
L=/c/strehl-scratch/impl/locks; R=C:/strehl-scratch/impl/qf-javanica/reh; N=$(date +%H%M%S)
T="$L/queue/$(date -u +%Y%m%dT%H%M%SZ)-qf-javanica.txt"; echo "qf-javanica rehearsal" > "$T"
until [ "$(ls $L/queue | sort | head -1)" = "$(basename "$T")" ] && [ ! -e $L/quiet.flag ] && mkdir $L/gpu.lock 2>/dev/null; do sleep 5; done
echo "qf-javanica rehearsal $(date +%H:%M:%S)" > $L/gpu.lock/owner.txt; rm "$T"
J="python -B jav.py"; H='{"shutter":65541,"every":2,"shorter":65546}'
at() { date -d "+$1 min" +%Y-%m-%dT%H:%M; }
world() { python -B world.py up $R/w$1 20; export JAV_BASE=$R/b$1 JAV_WORLD=$R/w$1/world.json JAV_STALE=60 JAV_ROLL_S=90 JAV_ROLL_EVERY_S=20; }
off='{"rule":{"mode":"off","max_rate_px_min":0.2,"minutes":15.0,"max_wait_min":20.0}}'
echo "== world $N-a: the night"; world $N-a
$J found; $J launch; $J host; $J arm "$(at 25)"; $J prove-timer; $J up; $J cmd camera_warm_up "$off"
$J expose 100 393226 800 4; $J shots bulb 60000; $J shots head 60000,60100 393226,65541
$J hold-switch off; $J hold-switch on; $J stand; $J plan 60000 60225 45 "$H"; $J pass P1 "$(at 4)"; $J release; $J shut
sleep 16; $J launch; $J plan 60015 60735 15 "$H"; (sleep 32; python -B world.py wedge $R/w$N-a) & $J pass P2 "$(at 3)"
$J recover; $J pass refused "$(at 3)"; $J expose 100 393226 800 4; $J plan 60030 60255 45 "$H"; $J pass P3 "$(at 4)"
$J hold-switch off; $J end; $J after; python -B world.py down $R/w$N-a
echo "== world $N-b: the driver killed in a pass"; sleep 5; world $N-b
$J found; $J launch; $J host; $J arm "$(at 25)"; $J up; $J cmd camera_warm_up "$off"; $J expose 100 393226 800 4
$J plan 60015 60735 15 "$H"; ($J pass K1 "$(at 9)" &); sleep 40
powershell -NoProfile -Command "Get-CimInstance Win32_Process | ? { \$_.CommandLine -match 'jav.py pass K1' -and \$_.Name -match 'python' } | % { Stop-Process -Id \$_.ProcessId -Force; 'driver stopped' }"
date +%H:%M:%S; sleep 125; tail -5 $R/b$N-b/deadman.log; tail -2 $R/w$N-b/thermostat.log; grep '"switch"' $R/w$N-b/plugs.jsonl | tail -2
python -B world.py down $R/w$N-b
rm -rf $L/gpu.lock; echo "== done $(date +%H:%M:%S)"
