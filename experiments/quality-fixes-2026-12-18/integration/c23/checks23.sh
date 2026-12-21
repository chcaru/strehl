#!/usr/bin/env bash
# Candidate 23: outside the lock. clippy --keep-going (every target checked, so counts compare) for the crates the
# candidate changes or that fail, head and base; then tests of the small crates, head and base, 6 threads.
# The two trees share one target folder, and Cargo names a workspace crate's artefacts by its path inside the
# workspace, so a crate checked in one tree can look fresh to the other. Before each side every source file of that
# tree's crates and the experiment files they include is touched, so every workspace crate is checked again there.
S=/c/strehl-scratch/impl/integration/c23/scripts; O=/c/strehl-scratch/impl/integration/c23/checks
B=/c/strehl-scratch/impl/integration/c23/base-wt
fresh() { T=${C23_TREE:-/c/strehl-scratch/impl/wt/qf-c23}; find $T/crates -type f -name "*.rs" -exec touch {} + 2>/dev/null; echo "touched $T"; }
for side in head base; do
  if [ $side = base ]; then export C23_TREE=$B; else unset C23_TREE; fi
  fresh
  for c in strehl-cli strehl-ui strehl-core strehl-edit strehl-raw-codec; do
    bash $S/cargo23.sh clippy --locked --keep-going -p $c --all-targets --no-deps -- -D warnings > $O/kg-clippy-$side-$c.log 2>&1
    e=$?
    echo "clippy-kg $side $c exit $e" | tee -a $O/checks-summary.txt
  done
done
for side in head base; do
  if [ $side = base ]; then export C23_TREE=$B; else unset C23_TREE; fi
  fresh
  for c in strehl-core strehl-edit strehl-raw strehl-plugin strehl-gpu strehl-capture; do
    bash $S/cargo23.sh test --locked -p $c -- --test-threads 6 > $O/test-$side-$c.log 2>&1
    e=$?
    echo "test $side $c exit $e $(grep -E '^test result' $O/test-$side-$c.log | awk '{p+=$4; f+=$6} END {print "passed " p " failed " f}')" | tee -a $O/checks-summary.txt
  done
done
