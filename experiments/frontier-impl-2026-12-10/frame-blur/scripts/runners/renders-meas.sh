#!/bin/sh
S=/c/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts
EXE=C:/strehl-scratch/impl/frame-blur/bin/strehl.exe
C=C:/strehl-scratch/impl/rig/caps/night3
python "$S/render.py" meas-n3 "$EXE" "$C/stack-1797078967033-12054" KEEP_MASTER=1 STREHL_PIXEL_SHIFT_ASSEMBLY=measured
python "$S/render.py" meas-n1 "$EXE" "$C/stack-1797077710177-12054" KEEP_MASTER=1 STREHL_PIXEL_SHIFT_ASSEMBLY=measured
python "$S/render.py" meas-n2 "$EXE" "$C/stack-1797078314399-12054" KEEP_MASTER=1 STREHL_PIXEL_SHIFT_ASSEMBLY=measured
echo done
