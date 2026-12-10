#!/usr/bin/env bash
# Frontier rig night, third sequence: seq1's dense stacks (the host refused the 121-plane run: its storage
# estimate of about 169 MB a frame did not fit D:) in chunks of 40 planes, then seq2's items with the
# product stack sized to fit. Stops at the first failure. Log: C:/strehl-scratch/frontier/rig/seq3.log
set -e
cd /c/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/rig
say() { echo "$(date +%H:%M:%S) == $*"; }

say "dense f/8, step 6, 1 s ISO 100"
python fr.py dense dense-f8 56140 56860 6 800 100 1.0
say "dense f/5.6, step 6, 0.5 s ISO 100 (span 60 units lower, optics lane)"
python fr.py dense dense-f56 56080 56860 6 560 100 0.5
say "dense f/7.1, step 6, 0.8 s ISO 100"
python fr.py dense dense-f71 56140 56860 6 710 100 0.8
say "fusion F1: the f/8 positions again at a quarter of the shutter time"
python fr.py dense dense-f8-quarter 56140 56860 6 800 100 0.25

say "focus repeatability: 56500 revisited from below, above and far"
python focusrep.py
python fr.py move focus-repeat

say "product-path stack: 55760..56780 step 20 (52 planes), 2 s ISO 100 f/8, one rung 0.2 s every second plane"
python fr.py product 55760 56780 20 800 100 2.0 0.2 every=2 tag=product

say "lamp series again (lamp on continuously since 01:50)"
python fr.py singles lamp-series-2 23055 800 800 60 0.4
python fr.py move lamp-series-2

say "darks: conversion-gain switch point (ISO 400, 500, 640), then four-shot darks at ISO 100 2.5 s"
python fr.py dark dark-iso400 23055 800 400 4 0.4
python fr.py dark dark-iso500 23055 800 500 4 0.4
python fr.py dark dark-iso640 23055 800 640 4 0.4
python fr.py dark4 dark4-iso100 23055 800 100 3 2.5
for t in dark-iso400 dark-iso500 dark-iso640 dark4-iso100; do python fr.py move $t; done

say "sequence 3 done"
