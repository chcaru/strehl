#!/bin/sh
# Lane step-thin: the measurements of one stack. Usage: sh analyse.sh <prefix> <null a arm> <null b arm>
# e.g. sh analyse.sh b K3ah K3bh. Pairs are run only for renders that exist.
cd /c/strehl-scratch/impl/step-thin || exit 1
p=$1; na=$2; nb=$3
M="python -I scripts/measure.py"
has() { [ -f out/$1/roi0.npy ]; }
run() { ref=$1; shift; list=""; for t in "$@"; do has $t && list="$list $t"; done; [ -n "$list" ] && has $ref && $M pair $p $ref $list; }
rm -f results/$p/pairs.log
[ -f results/$p/select.json ] || $M select $p ${p}W0-nr ${p}${na}-nr ${p}${nb}-nr ${p}W0-r
A="K2 K2h K3a K3b K3ah K3bh K4 K6"
r=""; nr=""; c=""
for a in $A; do r="$r ${p}$a-r"; nr="$nr ${p}$a-nr"; c="$c ${p}$a-c"; done
run ${p}W0-r $r $c ${p}Wh-r
run ${p}W0-nr $nr
run ${p}${na}-r ${p}${nb}-r ${p}K3a-r
run ${p}${na}-nr ${p}${nb}-nr ${p}K3a-nr
run ${p}Wh-r ${p}K4r-r ${p}K6r-r
run ${p}sK2n-r ${p}sK2f-r
