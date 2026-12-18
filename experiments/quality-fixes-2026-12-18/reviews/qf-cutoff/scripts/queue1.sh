#!/bin/sh
# Review qf-cutoff, renders: the CPU fold identity on a plane range of night 11's close-up, then the GPU proof.
# Every arm reuses the lane's full close-up alignment map (copied; store and choices left out).
cd "$(dirname "$0")" || exit 2
B=C:/strehl-scratch/impl/qf-review-cutoff/bin
CU=C:/strehl-scratch/impl/rig/caps/night11/product/stack-1797591159745-115392
MAP=C:/strehl-scratch/impl/qf-cutoff/render/c-off-full/cache
if python -I render.py cu16-base-cpu $B/strehl-base.exe $CU FOLD=cpu MAP_FROM=$MAP STREHL_FRAME_PARITY=0-15; then
  python -I render.py cu16-lane-cpu $B/strehl-lane.exe $CU FOLD=cpu MAP_FROM=$MAP STREHL_FRAME_PARITY=0-15
  echo "cu16-lane-cpu exit $?"
else
  echo "cu16-base-cpu failed or stopped: lane arm not run"
fi
python -I render.py cu-base-gpu $B/strehl-base.exe $CU MAP_FROM=$MAP
echo "cu-base-gpu exit $?"
python -I render.py cu-lane-gpu $B/strehl-lane.exe $CU MAP_FROM=$MAP
echo "cu-lane-gpu exit $?"
