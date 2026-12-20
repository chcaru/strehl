#!/bin/sh
# Review of qf-step34: per-cell band powers of the review's plants made from step 17 (two at a time).
cd "$(dirname "$0")"
R=C:/strehl-scratch/impl/qf-step34/runs
O=C:/strehl-scratch/impl/qf-review-step34/cells
run() { python -I peakrun.py python -I bands.py "$@" 2>&1 | sed "s|^|$(basename "$2"): |"; }
M=$R/s17-giv/master.tiff
run $M $O/p-blur02.npz blur:0.2 & run $M $O/p-blur03.npz blur:0.3 & wait
run $M $O/p-blur04.npz blur:0.4 & run $M $O/p-blur05.npz blur:0.5 & wait
run $M $O/p-band03-d17.npz band:0.3:d17 & run $M $O/p-band05-d17.npz band:0.5:d17 & wait
run $M $O/p-band07-d17.npz band:0.7:d17 & run $M $O/p-step07-d17.npz step:0.7:d17 & wait
run $M $O/p-band03-d34.npz band:0.3:d34 & run $M $O/p-band05-d34.npz band:0.5:d34 & wait
run $M $O/p-band07-d34.npz band:0.7:d34 & run $M $O/p-band10-d34.npz band:1.0:d34 & wait
echo plants-batch done
