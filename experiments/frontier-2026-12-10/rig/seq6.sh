#!/usr/bin/env bash
# Frontier rig night, sixth sequence: the optics lane's product-f71 (tonight's product stack again at f/7.1,
# every shutter a third of a stop shorter) placed before the heater goes back on, then what seq5 still owed
# (darks, lamp series after re-lighting, heater on, stillness with the furnace running).
# Started by the watcher that stops seq5 at its "darks" line. Log: C:/strehl-scratch/frontier/rig/seq6.log
set -e
cd /c/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/rig
say() { echo "$(date +%H:%M:%S) == $*"; }

say "move the f/8 product stack to C: (frees D: for the next one)"
python fr.py move product

say "product-f71: 55760..56780 step 20 (52 planes), 1.6 s ISO 100 f/7.1, one rung 1/6 s every second plane"
python fr.py product 55760 56780 20 710 100 1.6 0.1667 every=2 tag=product-f71
python fr.py move product-f71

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
say "sequence 6 done"
