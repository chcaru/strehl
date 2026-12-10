#!/usr/bin/env bash
# Frontier rig night, seventh sequence: how long the lamp takes to settle after being re-lit.
# The lamp was off for 1.8 min at 04:28-04:30 (darks) and wandered again right after (lamp-series-3, 1.7 %
# rms); it had been steady to 0.1 % at 04:15 after 2.4 h on. Lamp series (60 single RAWs, 2 min) at intervals
# with the lamp left on throughout. Log: C:/strehl-scratch/frontier/rig/seq7.log
set -e
# one instance only (two waiters may have been armed)
mkdir /c/strehl-scratch/frontier/rig/seq7.lock 2>/dev/null || { echo "$(date +%H:%M:%S) another instance holds seq7.lock: not started"; exit 0; }
cd /c/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/rig
say() { echo "$(date +%H:%M:%S) == $*"; }
n=4
for at in now 04:55 05:10 05:30; do
  if [ "$at" != "now" ]; then
    until [ "$(date +%H:%M)" \> "$at" ] || [ "$(date +%H:%M)" = "$at" ]; do sleep 10; done
  fi
  say "lamp series $n (lamp on continuously since 04:30:17)"
  python fr.py singles lamp-series-$n 23055 800 800 60 0.4
  python fr.py move lamp-series-$n
  n=$((n+1))
done
say "sequence 7 done"
