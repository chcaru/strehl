#!/bin/sh
# qf-lightwarn: planted copies of 20 planes (40 to 59) of the green-gold scarab, each read by the light reader
# and deleted, except those kept for the follow runs. Run from C:/strehl-scratch/impl/qf-lightwarn.
P=/c/strehl-scratch/impl/wt/qf-lightwarn/experiments/quality-fixes-2026-12-18/qf-lightwarn/plant-small.py
A=/c/strehl-scratch/impl/wt/qf-lampsteps/target/release/strehl-raw-archive.exe
SRC='D:/StrehlCaptures/stack-1796516720085-650'
one() {
  name=$1; members=$2; spec=$3; keep=$4
  python -I $P $A "$SRC" plants/$name 40 20 $members $spec || exit 1
  ./lightwarn-read.exe plants/$name scan/plant-$name.jsonl 3 > scan/plant-$name.summary.json
  echo "$name exit $?"; cat scan/plant-$name.summary.json; echo
  [ "$keep" = keep ] || rm -r -- plants/$name
}
one drift-1.006 1 drift:1.006
one drift-1.0025 1 drift:1.0025
one flash-0.03 1 flash:0.03
one step-0.90-all all step:50:0.90 keep
