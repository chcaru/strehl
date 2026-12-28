. /g/strehl-work/qf-review-stripes/env.sh; unset BENCH_PROGRAM BENCH_HISTORY; cd "$1"
for t in stripes arms "" guards; do f=scripts/test-bench${t:+-$t}.py; python -B $f > $D/out/set-$2-${t:-bench}.log 2>&1; echo "$2 ${t:-bench} exit $? $(tail -1 $D/out/set-$2-${t:-bench}.log) $(grep -E '^Ran' $D/out/set-$2-${t:-bench}.log)"; done
python -B scripts/test-help.py > $D/out/set-$2-help.log 2>&1; echo "$2 help exit $? $(tail -1 $D/out/set-$2-help.log) $(grep -E '^Ran' $D/out/set-$2-help.log)"
