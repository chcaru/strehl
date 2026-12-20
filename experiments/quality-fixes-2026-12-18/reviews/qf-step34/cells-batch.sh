#!/bin/sh
# Review of qf-step34: per-cell band powers of the lane's masters and of the review's plants (three at a time).
cd "$(dirname "$0")"
R=C:/strehl-scratch/impl/qf-step34/runs
O=C:/strehl-scratch/impl/qf-review-step34/cells
run() { python -I peakrun.py python -I bands.py "$@" 2>&1 | sed "s|^|$(basename "$2"): |"; }
run $R/s34-giv/master.tiff $O/s34-giv.npz &
run $R/s68-giv/master.tiff $O/s68-giv.npz &
run $R/s17-off/master.tiff $O/s17-off.npz &
wait
run $R/s34-off/master.tiff $O/s34-off.npz &
run $R/s68-off/master.tiff $O/s68-off.npz &
run $R/s17-giv/master.tiff $O/p-blur05.npz blur:0.5 &
wait
run $R/s17-giv/master.tiff $O/p-blur03.npz blur:0.3 &
run $R/s17-giv/master.tiff $O/p-blur02.npz blur:0.2 &
run $R/s17-giv/master.tiff $O/p-step07-d17.npz step:0.7:d17 &
wait
run $R/s17-giv/master.tiff $O/p-step07-d34.npz step:0.7:d34 &
run $R/s17-giv/master.tiff $O/p-band05-d17.npz band:0.5:d17 &
run $R/s17-giv/master.tiff $O/p-band05-d34.npz band:0.5:d34 &
wait
run $R/s17-giv/master.tiff $O/p-band03-d17.npz band:0.3:d17 &
run $R/s17-giv/master.tiff $O/p-band03-d34.npz band:0.3:d34 &
run $R/s17-giv/master.tiff $O/p-band02-d34.npz band:0.2:d34 &
wait
run $R/s17-giv/master.tiff $O/p-band07-d34.npz band:0.7:d34 &
run $R/s17-giv/master.tiff $O/p-step03-d17.npz step:0.3:d17 &
run $R/s17-giv/master.tiff $O/p-band02-d17.npz band:0.2:d17 &
wait
echo cells-batch done
