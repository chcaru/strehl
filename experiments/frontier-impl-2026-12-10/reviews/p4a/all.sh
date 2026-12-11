#!/bin/sh
cd /c/strehl-scratch/impl/p4a-review || exit 1
C=/c/strehl-scratch/frontier/caps/stack-1796903300319-8919
python render.py base-gpu bin-base/strehl.exe $C
python render.py head-gpu bin-head/strehl.exe $C
python render.py base-cpu bin-base/strehl.exe $C STREHL_GPU_FOLD=off
python render.py head-cpu bin-head/strehl.exe $C STREHL_GPU_FOLD=off
sh q4.sh
