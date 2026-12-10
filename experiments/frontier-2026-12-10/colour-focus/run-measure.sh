#!/bin/sh
# Colour-focus lane: the measurement chain on the existing stacks (read only), 3 workers.
#   sh run-measure.sh            (logs in C:/strehl-scratch/frontier/colour-focus/m/<name>.log)
export AUDIT_SCRATCH='C:\strehl-scratch\frontier\colour-focus'
HERE=/c/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/colour-focus
OUT=C:/strehl-scratch/frontier/colour-focus/m
CAP=D:/StrehlCaptures
run() { # name stack every
  python "$HERE/measure_rgb.py" "$CAP/$2" "$OUT/$1" --every "$3" --workers 3 > "$OUT/$1.log" 2>&1
  echo "$1 exit $?" >> "$OUT/chain.log"
}
mkdir -p "$OUT"
run m1 stack-1796815577662-6379 1
run bfly-f8 stack-1796648455445-2293 1
run bfly-f56 stack-1796590004308-2293 1
run scarab-f56 stack-1796268703331-23913 2
run e1 stack-1796817766087-6379 1
run close-f56 stack-1795860804269-14989 3
echo "chain done" >> "$OUT/chain.log"
