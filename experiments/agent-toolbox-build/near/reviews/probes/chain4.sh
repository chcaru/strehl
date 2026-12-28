. /g/strehl-work/tb-review-near/env.sh; cd $S/probes
python -B - <<'P'
import json; m=json.load(open('G:/strehl-work/tb-review-near/out/mixed-0.json')); R={0,1,2,5,7,8,9,12,14,15,17,18,19,20,22,24,26,29,30,31,36,38}
for k in ('old','new'): i=[m['mixed'].index(q) for q in m[k]]; print(k,'real',sum(q in R for q in i),'of',len(i))
print('both', len(set(m['old'])&set(m['new'])))
P
python -B myhairs.py > $S/out/myhairs.log 2>&1; echo "exit $?" >> $S/out/myhairs.log
python -B removals.py > $S/out/removals.log 2>&1; echo "exit $?" >> $S/out/removals.log
