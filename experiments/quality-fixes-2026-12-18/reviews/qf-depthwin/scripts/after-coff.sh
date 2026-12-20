#!/bin/sh
# qf-review-depthwin: once Coff has rendered (exit 0), make the close-up's window and its own0 variant and pin its
# warp map, before Cwin starts (P82 runs between them).
cd /c/strehl-scratch/impl/qf-review-depthwin || exit 1
until grep -q "Coff r1 stack exit 0 " ledger.txt; do sleep 5; done
cp work/Coff/warpmap.txt maps/close-coff.warpmap.txt
python -I scripts/window.py work/Coff/result.depth.tif win/C-q
python -I scripts/winvar.py win/C-q win/C-own0 own0
ls -la maps/close-coff.warpmap.txt win/C-q win/C-own0
cat win/C-q/window-stats.txt
