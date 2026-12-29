. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
until grep -q '^exit' r4-guards.log 2>/dev/null; do sleep 3; done
for t in 1_scratch 2_book 3_mark 4_make_by_itself; do python -B r4-probes.py P.test_$t > r4-p${t%%_*}.log 2>&1; echo "exit $?" >> r4-p${t%%_*}.log; done
