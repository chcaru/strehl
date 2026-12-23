#!/usr/bin/env bash
# Candidate 24: builds one crate's tests outside the lock, or runs them (called by lane24.py, which holds the lock).
#     tests24.sh build|run head|base <crate>
# strehl-cli and strehl-raw run without their examples: some do not compile on main either (integration.md section 42).
S=/c/strehl-scratch/impl/qf-c24; O=$S/checks
what=$1; side=$2; c=$3
sel=""; case $c in strehl-cli|strehl-raw) sel="--lib --bins --tests";; esac
if [ $what = build ]; then
  bash $S/cargo24.sh $side test --locked -p $c $sel --no-run > $O/tbuild-$side-$c.log 2>&1
  e=$?; echo "tbuild $side $c exit $e compiling $(grep -c 'Compiling strehl' $O/tbuild-$side-$c.log)" | tee -a $O/summary.txt
  exit $e
fi
bash $S/cargo24.sh $side test --locked --no-fail-fast -p $c $sel -- --test-threads 6 > $O/test-$side-$c.log 2>&1
e=$?
echo "test $side $c exit $e $(grep -E '^test result' $O/test-$side-$c.log | awk '{p+=$4; f+=$6; i+=$8} END {print "passed " p " failed " f " ignored " i}')" | tee -a $O/summary.txt
# a failing suite is a result, not a stop: the batch goes on
exit 0
