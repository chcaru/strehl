#!/usr/bin/env bash
# Frontier rig night, ninth sequence: the pixel-shift gate's refusals, A-B-A and by shutter time.
# The f/8 product stack (A, 03:55, 2 s: 22 of 52 groups refused) and the f/7.1 one (B, 04:17, 1.6 s: 36 of
# 52) differ in aperture, shutter and time of night. Here: A again (product-b: is the count the hour's?)
# and the same stack at 1 s with a 0.1 s rung (product-1s: is it the group's duration?). Heater off for
# both, as for A and B, and restored at the end whatever happened.
# Starts when seq7 (lamp series, fourth "moved" line) and seq8 (furnace2.log) are done.
# Log: C:/strehl-scratch/frontier/rig/seq9.log
cd /c/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/rig
say() { echo "$(date +%H:%M:%S) == $*"; }
until [ "$(grep -a -c ' moved ' /c/strehl-scratch/frontier/rig/seq7.log 2>/dev/null)" -ge 4 ] && grep -a -q "^exit=" /c/strehl-scratch/frontier/rig/furnace2.log 2>/dev/null; do sleep 5; done
say "heater off; wait 150 s for the furnace's fan to stop"
python fr.py heater off
sleep 150
say "product-b: the f/8 product stack again (55760..56780 step 20, 2 s, 0.2 s rung every second plane)"
python fr.py product 55760 56780 20 800 100 2.0 0.2 every=2 tag=product-b && python fr.py move product-b
say "product-1s: the same at 1 s with a 0.1 s rung"
python fr.py product 55760 56780 20 800 100 1.0 0.1 every=2 tag=product-1s && python fr.py move product-1s
say "heater back to as found"
python fr.py heater restore
say "sequence 9 done"
