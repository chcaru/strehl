#!/usr/bin/env bash
# Frontier rig night, fifth sequence: what was left of seq3 after the host refused the focus-repeat run
# (positions of one run must go in one direction), then seq4. Log: C:/strehl-scratch/frontier/rig/seq5.log
set -e
cd /c/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/rig
say() { echo "$(date +%H:%M:%S) == $*"; }

say "focus repeatability: 56500 revisited after travel, one run per frame"
python focusrep.py

say "product-path stack: 55760..56780 step 20 (52 planes), 2 s ISO 100 f/8, one rung 0.2 s every second plane"
python fr.py product 55760 56780 20 800 100 2.0 0.2 every=2 tag=product

say "capture-plan test: the dense f/8 span at 3.2 s ISO 100 and step 13 (equal capture time to dense-f8 at 1 s, step 6)"
python fr.py dense dense-f8-long 56140 56860 13 800 100 3.2

say "lamp series again (lamp on continuously since 01:50)"
python fr.py singles lamp-series-2 23055 800 800 60 0.4
python fr.py move lamp-series-2

say "darks: conversion-gain switch point (ISO 400, 500, 640), then four-shot darks at ISO 100 2.5 s"
python fr.py dark dark-iso400 23055 800 400 4 0.4
python fr.py dark dark-iso500 23055 800 500 4 0.4
python fr.py dark dark-iso640 23055 800 640 4 0.4
python fr.py dark4 dark4-iso100 23055 800 100 3 2.5
for t in dark-iso400 dark-iso500 dark-iso640 dark4-iso100; do python fr.py move $t; done

say "lamp series just after re-lighting (the darks had it off)"
python fr.py singles lamp-series-3 23055 800 800 60 0.4
python fr.py move lamp-series-3

say "heater back to as found (Heat 21 C); wait for the furnace"
python fr.py heater restore
if python heaterwait.py; then
  say "stillness with the furnace running, house asleep"
  python fr.py repeat stillC-800-0.4 56500 800 800 6 0.4
  python fr.py repeat stillC-320-1 56500 800 320 6 1.0
  python fr.py repeat stillC-100-3.2 56500 800 100 6 3.2
  python fr.py heater read
  for t in stillC-800-0.4 stillC-320-1 stillC-100-3.2; do python fr.py move $t; done
else
  say "furnace did not run: stillC skipped"
fi
say "sequence 5 done"
