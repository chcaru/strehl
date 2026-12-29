# The guards' set by turns on main and on the lane, five times each, in copies made by git archive
. /g/strehl-work/tb-review-stackrecipe/env.sh
for n in 1 2 3 4 5; do for t in main lane; do
  python -B $S/${t}copy/scripts/test-bench-guards.py > $S/r3-g-$t-$n.log 2>&1; echo "$t $n exit $? $(grep -E '^(Ran|OK|FAILED)' $S/r3-g-$t-$n.log | tr '\n' ' ') $(grep -E '^(FAIL|ERROR):' $S/r3-g-$t-$n.log | tr '\n' ' ')" >> $S/r3-guards.log
done; done; echo done >> $S/r3-guards.log
