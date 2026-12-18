#!/bin/bash
# Reviewer qf-review-gate, attack 7: the default gate (strehl pixel-shift: witness, windows first, judge) over whole
# captures, switch off and on, this reviewer's build (with the gain bound). CPU only (STREHL_GPU_FOLD=off); inputs
# read only; a private cache; no STREHL_* inherited.
set -u
EXE=/c/strehl-scratch/impl/qf-review-gate/bin/strehl-qr.exe
OUT=/c/strehl-scratch/impl/qf-review-gate/counts
mkdir -p "$OUT"
for v in $(env | grep -o '^STREHL_[A-Z_]*'); do unset "$v"; done
export STREHL_CACHE_DIR='C:\strehl-scratch\impl\qf-review-gate\cache-counts' RAYON_NUM_THREADS=8 STREHL_GPU_FOLD=off
for pair in "$@"; do
  name=${pair%%=*}; dir=${pair#*=}
  for arm in off on; do
    if [ "$arm" = on ]; then export STREHL_GROUP_CHECK_GAIN=on; else unset STREHL_GROUP_CHECK_GAIN; fi
    "$EXE" pixel-shift "$dir" --json "$(cygpath -w "$OUT/$name-$arm.json")" > "$OUT/$name-$arm.txt" 2>&1
    echo "$name $arm exit $?" | tee -a "$OUT/exits.txt"
  done
done
