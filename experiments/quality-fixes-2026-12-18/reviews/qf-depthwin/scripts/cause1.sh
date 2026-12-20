#!/bin/sh
# qf-review-depthwin, cause test 1: the dragonfly's cluster under the window with the ensemble blend off.
# Arms: Doff (today), Dwin3 (window), Dglob3 (selection-only global window), Dens (window, ensemble off),
# Doffens (ensemble off alone). Reads the cluster's 16 px block and the 128 px box, and the glare set's gain.
cd /c/strehl-scratch/impl/qf-review-depthwin || exit 1
A=/c/strehl-scratch/impl/qf-depthwin/work
M=work
for t in "$A/Doff" "$A/Dwin3" "$A/Dglob3" "$M/Dens" "$M/Doffens"; do
  echo "== $t"
  python -I scripts/scatter.py box 5776 2752 16 16 "$t/master.tiff"
  python -I scripts/scatter.py box 5712 2688 128 128 "$t/master.tiff"
done
echo "== glare set gain (mean luma over the set, against Doff)"
python -I scripts/pl.py gain tables/glare-set-dfly.npz "$A/Doff/master.tiff" "$A/Dwin3/master.tiff" "$M/Dens/master.tiff" "$M/Doffens/master.tiff"
