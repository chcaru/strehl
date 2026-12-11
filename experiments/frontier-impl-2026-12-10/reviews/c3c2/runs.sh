#!/bin/sh
# Reviewer of lane c3c2: real-data controls (read-only over the captures).
S=/c/strehl-scratch/impl/wt/c3c2/target/release/strehl.exe
CAPS=/c/strehl-scratch/frontier/caps
O=/c/strehl-scratch/impl/c3c2-review/out
mkdir -p $O
STILLD=$CAPS/stack-1796906514061-8919
SKIRT=$CAPS/stack-1796898880610-8919
FLAT=$CAPS/stack-1796895967525-8919
DARK=$CAPS/stack-1796905771911-8919
run() { name="$1"; shift; "$S" "$@" --json "$O/$name.json" > "$O/$name.log" 2>&1; echo "$name exit $?"; }
# every consecutive pair of the stillD series (same exposure against itself)
i=0
while [ $i -lt 29 ]; do j=$((i+1)); run "self-$i-$j" stillness probe $STILLD --pair $i,$j; i=$j; done
# planted blur sweep on two pairs
for p in 8,9 14,15; do for b in 0.1 0.2 0.3 0.5 0.7 1.0; do run "plant-${p%,*}-$b" stillness probe $STILLD --pair $p --plant-blur $b; done; done
# skirt: list groups first
run skirt-default stillness probe $SKIRT
# flat-iso100: alternating 3.2 / 0.8 s single shots
k=0
while [ $k -lt 12 ]; do run "flat-$k-$((k+1))" stillness probe $FLAT --pair $k,$((k+1)); k=$((k+2)); done
run flat-self-0-2 stillness probe $FLAT --pair 0,2
run flat-self-1-3 stillness probe $FLAT --pair 1,3
# dark frames (lamp off): no signal, level floor off
run dark-0-1 stillness probe $DARK --pair 0,1 --level-min 0
run dark-0-1-floor stillness probe $DARK --pair 0,1
