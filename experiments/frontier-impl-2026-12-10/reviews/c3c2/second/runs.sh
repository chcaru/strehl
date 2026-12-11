#!/bin/sh
# Reviewer of lane c3c2, second review: the reworked probe on data its floors were not fitted on.
S=/c/strehl-scratch/impl/wt/c3c2/target/release/strehl.exe
O=/c/strehl-scratch/impl/c3c2-review2/out
R=/c/strehl-scratch/impl/rig/caps
mkdir -p $O
# C-hold: folders in order (long, short, long, short, ...), 24 of each.
L=""; Sh=""
i=0
while IFS="$(printf '\t')" read dir sh iso heat; do
  if [ $((i % 2)) -eq 0 ]; then L="$L $dir"; else Sh="$Sh $dir"; fi
  i=$((i+1))
done < /c/strehl-scratch/impl/c3c2-review2/chold.tsv
set -- $L; LL="$*"; set -- $Sh; SS="$*"
pair() { name="$1"; a="$2"; b="$3"; "$S" stillness probe --long $a/*.straw --short $b/*.straw --json $O/$name.json > $O/$name.log 2>&1; echo "$name exit $?"; }
k=1; prev=""
for d in $LL; do if [ -n "$prev" ]; then pair "ll-$k" $prev $d; k=$((k+1)); fi; prev=$d; done
k=1; prev=""
for d in $SS; do if [ -n "$prev" ]; then pair "ss-$k" $prev $d; k=$((k+1)); fi; prev=$d; done
# long i against the next probe's short (a minute later)
set -- $SS; k=1
for d in $LL; do shift 1 2>/dev/null || break; [ -n "$1" ] || break; pair "lx-$k" $d $1; k=$((k+1)); done
# D-product: each base (2 s) against the highlight (1/5 s) at the same plane, same ISO.
D=$R/stack-1796949550043-8919
python - "$D" > $O/dprod-pairs.txt <<'EOF'
import json, sys
ev = [json.loads(l) for l in open(sys.argv[1] + '/events.jsonl')]
c = [e['data'] for e in ev if e['event'] == 'capture_intent']
last_base = {}
for i, d in enumerate(c):
    if d['tier'] == 'base':
        last_base[d['target']] = i
    elif d['tier'] == 'highlight' and d['target'] in last_base:
        print(last_base[d['target']], i, d['target'])
EOF
while read b h t; do "$S" stillness probe $D --pair $b,$h --json $O/dp-$t.json > $O/dp-$t.log 2>&1; echo "dp-$t exit $?"; done < $O/dprod-pairs.txt
