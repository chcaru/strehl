#!/usr/bin/env bash
# Frontier rig night, the quiet-house sequence (after 02:30, heater off). Stops at the first failure.
# Log: C:/strehl-scratch/frontier/rig/seq1.log
set -e
cd /c/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/rig
say() { echo "$(date +%H:%M:%S) == $*"; }

say "heater off"
python fr.py heater off

say "stillness, house asleep (same four settings as stillA)"
python fr.py repeat stillB-3200-0.1 56500 800 3200 6 0.1
python fr.py repeat stillB-800-0.4 56500 800 800 6 0.4
python fr.py repeat stillB-320-1 56500 800 320 6 1.0
python fr.py repeat stillB-100-3.2 56500 800 100 6 3.2

say "veil V1: glint-skirt bracket at f/8, ISO 100, the series twice"
python fr.py repeat skirt-f8 56500 800 100 2 0.004 0.0167 0.0667 0.25 1 4 15

for t in stillB-3200-0.1 stillB-800-0.4 stillB-320-1 stillB-100-3.2 skirt-f8; do python fr.py move $t; done

say "dense f/8, step 6, 1 s ISO 100"
python fr.py dense dense-f8 56140 56860 6 800 100 1.0
python fr.py move dense-f8

say "dense f/5.6, step 6, 0.5 s ISO 100 (span 60 units lower, optics lane)"
python fr.py dense dense-f56 56080 56860 6 560 100 0.5
python fr.py move dense-f56

say "dense f/7.1, step 6, 0.8 s ISO 100"
python fr.py dense dense-f71 56140 56860 6 710 100 0.8
python fr.py move dense-f71

say "sequence 1 done"
