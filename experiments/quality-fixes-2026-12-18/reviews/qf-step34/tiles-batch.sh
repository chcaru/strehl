#!/bin/sh
# Review of qf-step34: per-tile coherent gain of the lane's arms and the controls (two at a time).
cd "$(dirname "$0")"
R=C:/strehl-scratch/impl/qf-step34/runs
O=C:/strehl-scratch/impl/qf-review-step34/tiles
run() { python -I peakrun.py python -I tilegain.py "$@" 2>&1 | grep -v Warning | sed "s|^|$(basename "$1"): |"; }
run $O/s34-giv.npz $R/s17-giv/master.tiff $R/s34-giv/master.tiff & run $O/s68-giv.npz $R/s17-giv/master.tiff $R/s68-giv/master.tiff & wait
run $O/c-blur05.npz $R/s17-giv/master.tiff plant:blur05 & run $O/c-noise.npz $R/s17-giv/master.tiff plant:noise & wait
run $O/s34-off.npz $R/s17-off/master.tiff $R/s34-off/master.tiff & run $O/s17off-vs-giv.npz $R/s17-giv/master.tiff $R/s17-off/master.tiff & wait
echo tiles-batch done
