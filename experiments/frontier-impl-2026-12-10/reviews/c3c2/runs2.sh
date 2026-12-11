#!/bin/sh
# Reviewer of lane c3c2: coherent width on other selections (read-only over the captures).
S=/c/strehl-scratch/impl/wt/c3c2/target/release/strehl.exe
C=/c/strehl-scratch/frontier/caps
O=/c/strehl-scratch/impl/c3c2-review/out
D="$C/stack-1796900092655-8919 $C/stack-1796900324430-8919 $C/stack-1796900554801-8919 $C/stack-1796900787786-8919"
L="$C/stack-1796904022337-8919 $C/stack-1796904475001-8919"
run() { name="$1"; shift; "$S" coherent-width "$@" --json "$O/$name.json" > "$O/$name.log" 2>&1; echo "$name exit $?"; }
run cw-head $D
run cw-long $L
# a survey-sized cluster: 25 planes at step 6, and 26 at step 12, centred on the stack
run cw-25at6 $D --window 56428..56572
run cw-26at12 $D --every 2 --window 56350..56650
# the lower and the upper half of the stack
run cw-lowhalf $D --window 56140..56500
run cw-highhalf $D --window 56500..56860
