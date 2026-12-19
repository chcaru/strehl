#!/bin/bash
# Reviewer qf-review-gate: CPU-only real-frame tests (no device: STREHL_GPU_FOLD=off), inputs read only, a private
# cache, no STREHL_* inherited. Usage: run-cpu.sh <test exe> <job>
set -u
T=$1
JOB=$2
OUT=/c/strehl-scratch/impl/qf-review-gate/out
mkdir -p "$OUT"
for v in $(env | grep -o '^STREHL_[A-Z_]*'); do unset "$v"; done
export STREHL_CACHE_DIR='C:\strehl-scratch\impl\qf-review-gate\cache-cpu' RAYON_NUM_THREADS=8 STREHL_GPU_FOLD=off
C='C:\strehl-scratch\impl\rig\caps\night11\C\stack-1797596038605-115392'
g() { local a=$1; printf '%s\\frame-%06d.ARW.straw,%s\\frame-%06d.ARW.straw,%s\\frame-%06d.ARW.straw,%s\\frame-%06d.ARW.straw' \
  "$C" $a "$C" $((a+1)) "$C" $((a+2)) "$C" $((a+3)); }
arm() { if [ "$1" = on ]; then export STREHL_GROUP_CHECK_GAIN=on; else unset STREHL_GROUP_CHECK_GAIN; fi; }
case "$JOB" in
weave)
  # Set C 8 s: clean groups 2, 8, 13; the real fall-backs 9, 10; the near misses 5, 11, 14, 15. As shot.
  for a in on off; do
    arm $a
    QR_GROUPS="$(g 5);$(g 29);$(g 49);$(g 33);$(g 37);$(g 17);$(g 41);$(g 53);$(g 57)" QR_SCALES="1,1,1" \
      "$T" qr_gain_weave --ignored --nocapture > "$OUT/weave-real-$a.txt" 2>&1
    echo "weave-real $a exit $?" | tee -a "$OUT/exits.txt"
  done
  # Plants on clean group 8 (member 3): one gain for every colour, and a change of colour too.
  arm on
  QR_GROUPS="$(g 29)" QR_MEMBER=3 \
    QR_SCALES="1,1,1;0.98,0.98,0.98;0.95,0.95,0.95;0.9,0.9,0.9;0.8,0.8,0.8;1.02,1.02,1.02;1.05,1.05,1.05;1.1,1.1,1.1;0.99,1,1.01;0.97,1,1.03;0.95,1,1.05;0.9,0.93,0.96" \
    "$T" qr_gain_weave --ignored --nocapture > "$OUT/weave-plant-on.txt" 2>&1
  echo "weave-plant on exit $?" | tee -a "$OUT/exits.txt"
  ;;
moves)
  # Planted moves x gains on three textures, both arms.
  P1="$C\\frame-000005.ARW.straw"
  P2="${QR_P2}"
  P3="${QR_P3}"
  for a in off on; do
    arm $a
    QR_PLANTS="$P1;$P2;$P3" QR_MOVES="0.2,0.3,0.4,0.45,0.5,0.55,0.6,0.75,1,1.5,2" QR_AXES="x,y,d" \
      QR_GAINS="0.9,0.95,0.98,1,1.02,1.05,1.1" \
      "$T" qr_move_gain_map --ignored --nocapture > "$OUT/moves-$a.txt" 2>&1
    echo "moves $a exit $?" | tee -a "$OUT/exits.txt"
  done
  ;;
*)
  echo "unknown job $JOB"; exit 2;;
esac
