. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
STREHL_TEST_MADE='G:\strehl-work\tb-review-stackrecipe\made5' python -B "$W/scripts/test-bench-withstack.py" -v > r5-withstack2.log 2>&1; echo "exit $?" >> r5-withstack2.log
mkdir -p helphome; BENCH_HOME='G:\strehl-work\tb-review-stackrecipe\helphome' python -B "$W/scripts/test-help.py" -v > r5-help2.log 2>&1; echo "exit $?" >> r5-help2.log
