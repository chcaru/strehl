#!/bin/sh
# Lane c3c2 rework, final pass (read-only over the captures).
X=/c/strehl-scratch/impl/wt/c3c2/target/release/examples/c3c2-rework-scratch.exe
S=/c/strehl-scratch/impl/wt/c3c2/target/release/strehl.exe
C=/c/strehl-scratch/frontier/caps
O=/c/strehl-scratch/impl/c3c2/final
mkdir -p $O
STILLD=$C/stack-1796906514061-8919
SKIRT=$C/stack-1796898880610-8919
D2=$C/stack-1796900324430-8919
DENSE="$C/stack-1796900092655-8919 $C/stack-1796900324430-8919 $C/stack-1796900554801-8919 $C/stack-1796900787786-8919"
run() { name="$1"; shift; "$S" "$@" > $O/$name.log 2>&1; echo "$name exit $?"; }
run cli-self-8-9 stillness probe $STILLD --pair 8,9 --json $O/cli-self-8-9.json
run cli-plant-8-9-0.3 stillness probe $STILLD --pair 8,9 --plant-blur 0.3
run cli-slip-8-9 stillness probe $STILLD --pair 8,9 --plant-slip 3=2
run cli-furnace-12-8 stillness probe $STILLD --pair 12,8
L=$(ls /c/strehl-scratch/impl/rig/caps/stack-1796948026192-8919/*.straw 2>/dev/null)
run cli-skirt-4-0.25 stillness probe $SKIRT --long-shutter 4 --short-shutter 0.25
run cli-width-dense coherent-width $DENSE --json $O/cli-width-dense.json
run cli-width-25at6 coherent-width $DENSE --window 56428..56572
run cli-width-26at12 coherent-width $DENSE --every 2 --window 56350..56650
$X consecutive $STILLD > $O/stilld-consec.txt 2>&1; echo "stilld consecutive exit $?"
while read tag l s; do $X byhand $tag $l $s; done < /c/strehl-scratch/impl/c3c2/out/chold-list.txt > $O/chold.txt 2>&1; echo "chold exit $?"
$X pairs $SKIRT 4,3 5,3 11,10 12,10 5,4 12,11 3,10 4,11 5,12 6,5 13,12 6,3 13,10 > $O/skirt.txt 2>&1; echo "skirt exit $?"
$X pairs $D2 15,14 16,14 18,14 14,15 14,16 14,18 20,14 24,14 > $O/dense-focus.txt 2>&1; echo "dense focus exit $?"
$X plant $STILLD 8,9 0.1 0.2 0.3 0.5 > $O/plant-8-9.txt 2>&1; echo "plant 8,9 exit $?"
$X plant $STILLD 14,15 0.1 0.2 0.3 0.5 > $O/plant-14-15.txt 2>&1; echo "plant 14,15 exit $?"
$X furnace $STILLD > $O/furnace.txt 2>&1; echo "furnace exit $?"
$X synth > $O/synth.txt 2>&1; echo "synth exit $?"
SCRATCH_ANNULUS=1 $X synth > $O/synth-annulus.txt 2>&1; echo "synth annulus exit $?"
