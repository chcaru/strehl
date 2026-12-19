#!/bin/bash
# Lane qf-gate, control 5: the default gate (strehl pixel-shift: witness, windows first, judge) over whole
# captures, switch off and on. CPU only (STREHL_GPU_FOLD=off keeps group checks off the device); inputs read only; a private cache; no STREHL_* inherited.
set -u
EXE=/c/strehl-scratch/impl/qf-gate/bin/strehl-qfgate.exe
OUT=/c/strehl-scratch/impl/qf-gate/counts
mkdir -p "$OUT"
for v in $(env | grep -o '^STREHL_[A-Z_]*'); do unset "$v"; done
export STREHL_CACHE_DIR='C:\strehl-scratch\impl\qf-gate\cache-counts' RAYON_NUM_THREADS=8 STREHL_GPU_FOLD=off
for pair in \
  "c8=C:\\strehl-scratch\\impl\\rig\\caps\\night11\\C\\stack-1797596038605-115392" \
  "c1=C:\\strehl-scratch\\impl\\rig\\caps\\night11\\C\\stack-1797596621248-115392" \
  "butterfly=D:\\StrehlCaptures\\stack-1796648455445-2293"; do
  name=${pair%%=*}; dir=${pair#*=}
  for arm in off on; do
    if [ "$arm" = on ]; then export STREHL_GROUP_CHECK_GAIN=on; else unset STREHL_GROUP_CHECK_GAIN; fi
    "$EXE" pixel-shift "$dir" --json "$(cygpath -w "$OUT/$name-$arm.json")" > "$OUT/$name-$arm.txt" 2>&1
    echo "$name $arm exit $?" | tee -a "$OUT/exits.txt"
  done
done
