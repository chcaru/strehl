. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
for t in withstack:test-bench-withstack.py help:test-help.py env:test-bench-env.py guards:test-bench-guards.py; do
  python -B "$W/scripts/${t#*:}" -v > r4-${t%%:*}.log 2>&1; echo "exit $?" >> r4-${t%%:*}.log; done
