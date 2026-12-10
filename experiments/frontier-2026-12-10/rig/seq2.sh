#!/usr/bin/env bash
# Frontier rig night, second sequence (after seq1). Stops at the first failure.
# Log: C:/strehl-scratch/frontier/rig/seq2.log
set -e
cd /c/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/rig
say() { echo "$(date +%H:%M:%S) == $*"; }

say "fusion F1: the f/8 positions again at a quarter of the shutter time"
python fr.py dense dense-f8-quarter 56140 56860 6 800 100 0.25
python fr.py move dense-f8-quarter

say "focus repeatability: return to 56500 from both sides and from far"
python fr.py singles focus-return 56500 800 800 1 0.4
python fr.py singles focus-walk 56500 800 800 1 0.4
python - <<'EOF'
import fr, night, rigx
code = fr.code_for(0.4)
pos = [56500, 56500, 56000, 56500, 57000, 56500, 54600, 56500, 58500, 56500, 56494, 56500, 56506, 56500]
fr.run_positions('focus-repeat', pos, 800, 800, [code] * len(pos), 1, 'single RAWs: 56500 revisited from below, above and far; and +-6 units')
EOF
for t in focus-return focus-walk focus-repeat; do python fr.py move $t; done

say "product-path stack of the head: 54600..57400 step 20, 2 s ISO 100 f/8, one rung 0.2 s every second plane"
python fr.py product 54600 57400 20 800 100 2.0 0.2 every=2 tag=product

say "lamp series again (lamp on continuously since 01:50)"
python fr.py singles lamp-series-2 23055 800 800 60 0.4
python fr.py move lamp-series-2

say "darks: conversion-gain switch point (ISO 400, 500, 640), then four-shot darks at ISO 100 2.5 s"
python fr.py dark dark-iso400 23055 800 400 4 0.4
python fr.py dark dark-iso500 23055 800 500 4 0.4
python fr.py dark dark-iso640 23055 800 640 4 0.4
python fr.py dark4 dark4-iso100 23055 800 100 3 2.5
for t in dark-iso400 dark-iso500 dark-iso640 dark4-iso100; do python fr.py move $t; done

say "sequence 2 done"
