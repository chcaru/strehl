#!/usr/bin/env bash
# Candidate 23: the tests that need the lock, per side (head, then base): touch the tree's crate sources (the trees
# share one target folder and Cargo names a workspace crate's artefacts by its path in the workspace), build the test
# binaries outside the lock, then run them under lock23.py (Git's bash named in full: lock23.py starts it from Python).
# strehl-cli without its examples: build-demosaic-truth does not compile on main of 2026-12-20 either.
S=/c/strehl-scratch/impl/integration/c23/scripts; O=/c/strehl-scratch/impl/integration/c23/checks
B=/c/strehl-scratch/impl/integration/c23/base-wt
GB='C:/PROGRA~1/Git/bin/bash.exe'
SW='C:/strehl-scratch/impl/integration/c23/scripts/cargo23.sh'
for side in head base; do
  if [ $side = base ]; then export C23_TREE=$B; else unset C23_TREE; fi
  T=${C23_TREE:-/c/strehl-scratch/impl/wt/qf-c23}
  find $T/crates -type f -name "*.rs" -exec touch {} + 2>/dev/null
  for c in strehl-cli strehl-ui strehl-raw-codec; do
    if [ $c = strehl-cli ]; then sel="--lib --bins --tests"; else sel=""; fi
    bash $S/cargo23.sh test --locked -p $c $sel --no-run > $O/b3-$side-$c.log 2>&1
    echo "build3 $side $c exit $? compiling $(grep -c Compiling $O/b3-$side-$c.log)" | tee -a $O/checks-summary.txt
    python -I $S/lock23.py t3-$side-$c --min-gb 20 -- "$GB" "$SW" test --locked -p $c $sel -- --test-threads 6 > $O/t3-$side-$c.log 2>&1
    e=$(tail -1 $O/t3-$side-$c.log | grep -oE '[0-9]+$')
    echo "test3 $side $c exit $e $(grep -E '^test result' $O/t3-$side-$c.log | awk '{p+=$4; f+=$6} END {print "passed " p " failed " f}')" | tee -a $O/checks-summary.txt
  done
done
export C23_TREE=$B
find $B/crates -type f -name "*.rs" -exec touch {} + 2>/dev/null
for c in strehl-cli strehl-core; do
  bash $S/cargo23.sh clippy --locked --keep-going -p $c --all-targets --no-deps -- -D warnings > $O/kg2-clippy-base-$c.log 2>&1
  echo "clippy-kg2 base $c exit $?" | tee -a $O/checks-summary.txt
done
