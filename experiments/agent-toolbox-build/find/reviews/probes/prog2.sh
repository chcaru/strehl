W=G:/strehl-work/tb-review-find2; B=G:/strehl-work/help-run/bin; P=f09ec43b3
export BENCH_PROGRAM=$B/strehl-main-$P.exe BENCH_HISTORY=$B/strehl-history-main-$P.exe
unset BENCH_SHELF BENCH_HOME BENCH_KEPT
cd C:/strehl-scratch/impl/wt/tb-review-find2 || exit 2
export PROG=1 NEED=12 GB=4.5 MY_STORE=$W/prog/store WAIT=10800 LOG_ON=1
echo "head $(git rev-parse --short HEAD), lane 14ce653f5"
bash $W/scratch/go-prog.sh scripts/test-help.py Binds.test_the_second_line_is_what_happens 2>&1 | grep -v "^bench:" | tail -12
