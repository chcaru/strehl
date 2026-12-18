#!/bin/bash
# Lane qf-gate, controls 1-3: qf_gain_fallback (the review's qhr_gain_fallback, in-loop form) on night 11's
# set C (8 s), once per arm. CPU only; inputs read only; a private cache.
set -u
OUT=/c/strehl-scratch/impl/qf-gate/fallback
mkdir -p "$OUT"
T=$1   # the release test harness
for v in $(env | grep -o '^STREHL_[A-Z_]*'); do unset "$v"; done
export STREHL_CACHE_DIR='C:\strehl-scratch\impl\qf-gate\cache-fallback' RAYON_NUM_THREADS=8 STREHL_GPU_FOLD=off
C='C:\strehl-scratch\impl\rig\caps\night11\C\stack-1797596038605-115392'
g() { local a=$1; printf '%s\\frame-%06d.ARW.straw,%s\\frame-%06d.ARW.straw,%s\\frame-%06d.ARW.straw,%s\\frame-%06d.ARW.straw' \
  "$C" $a "$C" $((a+1)) "$C" $((a+2)) "$C" $((a+3)); }
for arm in off on; do
  if [ "$arm" = on ]; then export STREHL_GROUP_CHECK_GAIN=on; else unset STREHL_GROUP_CHECK_GAIN; fi
  # Clean groups 2, 8, 13, member 3 scaled.
  QF_GROUPS="$(g 5);$(g 29);$(g 49)" QF_GAINS="1,0.98,0.95,0.9" QF_MEMBER=3 \
    "$T" qf_gain_fallback --ignored --nocapture > "$OUT/clean-$arm.txt" 2>&1
  echo "clean $arm exit $?" | tee -a "$OUT/exits.txt"
  # The real fall-backs (groups 9, 10) and the near misses (5, 11, 14, 15), unscaled.
  QF_GROUPS="$(g 33);$(g 37);$(g 17);$(g 41);$(g 53);$(g 57)" QF_GAINS="1" \
    "$T" qf_gain_fallback --ignored --nocapture > "$OUT/real-$arm.txt" 2>&1
  echo "real $arm exit $?" | tee -a "$OUT/exits.txt"
  # Planted: still and a subject patch of member 3 moved 0.5, 0.6, 0.75, 1 and 2 photosites (run as plant2-<arm>.txt), at three gains.
  QF_PLANT="$C\\frame-000005.ARW.straw" QF_MOVES="0.5,0.6,0.75,1,2" QF_GAINS="1,0.95,0.9" \
    "$T" qf_gain_fallback --ignored --nocapture > "$OUT/plant-$arm.txt" 2>&1
  echo "plant $arm exit $?" | tee -a "$OUT/exits.txt"
done
