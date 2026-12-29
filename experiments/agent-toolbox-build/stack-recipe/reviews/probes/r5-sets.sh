. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
for t in withstack:test-bench-withstack.py help:test-help.py env:test-bench-env.py guards1:test-bench-guards.py guards2:test-bench-guards.py guards3:test-bench-guards.py guards4:test-bench-guards.py guards5:test-bench-guards.py; do
  python -B "$W/scripts/${t#*:}" -v > r5-${t%%:*}.log 2>&1; echo "exit $?" >> r5-${t%%:*}.log; done
