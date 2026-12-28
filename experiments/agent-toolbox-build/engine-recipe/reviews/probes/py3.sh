. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until tail -1 tests3-lib.log 2>/dev/null | grep -q "^exit"; do sleep 4; done
cd $W; git log -1 --format=%h; unset STREHL_CAPTURES STREHL_FOURSHOT_CAPTURES; export BENCH_STORE='G:\strehl-work\tb-review-engine-recipe\store' BENCH_HOME='G:\strehl-work\tb-review-engine-recipe\home'
export BENCH_HISTORY=$(cygpath -w $S/bin/strehl-history-dd47e97d3-*.exe) BENCH_PROGRAM=$(cygpath -w $S/bin/strehl-dd47e97d3-*.exe)
for t in shelf bench-given bench-finish history; do python -B scripts/test-$t.py > $S/py3-$t.log 2>&1; echo "$t exit $? $(grep '^Ran\|^OK\|^FAILED' $S/py3-$t.log | tr '\n' ' ')"; done
BENCH_HISTORY=$(cygpath -w $S/bin/strehl-history-main-e5c4661d1-*.exe) python -B scripts/test-history.py > $S/py3-history-main.log 2>&1; echo "history by main's program $? $(grep '^Ran\|^OK\|^FAILED' $S/py3-history-main.log | tr '\n' ' ')"
