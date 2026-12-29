#!/bin/bash
# As pysets-program.sh of the root, but for the reviewer's OWN worktree (that script changes into the main checkout) and own folders.
W=G:/strehl-work/tb-review-find2; B=G:/strehl-work/help-run/bin; P=f09ec43b3
mkdir -p $W/prog/local $W/prog/tmp $W/prog/store
export BENCH_PROGRAM=$B/strehl-main-$P.exe BENCH_HISTORY=$B/strehl-history-main-$P.exe
unset BENCH_SHELF BENCH_HOME BENCH_KEPT
cd C:/strehl-scratch/impl/wt/tb-review-find2 || exit 2
echo "with a program ($P) on $(git rev-parse --short HEAD)"
export PROG=1 NEED=12 GB=4.5 MY_STORE=$W/prog/store WAIT=${WAIT:-10800} LOG_ON=1
sed "s#export LOCALAPPDATA=\$W/local APPDATA=\$W/local TEMP=\$W/tmp TMP=\$W/tmp#export LOCALAPPDATA=\$W/prog/local APPDATA=\$W/prog/local TEMP=\$W/prog/tmp TMP=\$W/prog/tmp#" $W/scratch/go.sh > $W/scratch/go-prog.sh
bash $W/scratch/go-prog.sh experiments/agent-toolbox-build/with-a-program.py "$@"
echo "exit $?"
