#!/bin/sh
# Colour-focus lane, second chain (two workers: about 5 GB each at peak): the coin cell at f/5.6 and the
# close-focus f/5.6 stack. Resumable; outputs under the lane scratch.
S=/c/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/colour-focus
O=C:/strehl-scratch/frontier/colour-focus/m
run() {
  name=$1; stack=$2; every=$3
  python "$S/measure_rgb.py" "D:/StrehlCaptures/$stack" "$O/$name" --every "$every" --workers 2 > "$O/$name.log" 2>&1
  echo "$name exit $?" >> "$O/chain.log"
}
run coin-f56 stack-1794689780304-11226 2
run close-f56 stack-1795860804269-14989 3
