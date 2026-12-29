. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S; : > r6-sets.log
for t in bench-withstack help bench-env bench-guards bench bench-given bench-lost bench-masters bench-measure bench-outline bench-remake bench-whole shelf studies; do
  python -B "$W/scripts/test-$t.py" -v > r6-set-$t.log 2>&1; c=$?; echo "$t: $(grep -a '^Ran' r6-set-$t.log | tail -n 1) $(grep -aE '^(OK|FAILED)' r6-set-$t.log | tail -n 1) exit $c" >> r6-sets.log
done; echo "exit 0" >> r6-sets.log
