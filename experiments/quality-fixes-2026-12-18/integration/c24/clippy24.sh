#!/usr/bin/env bash
# Candidate 24: clippy, head against base, every target, --keep-going so the counts compare. Outside the lock.
# A summary line a crate and side in checks/summary.txt; the full logs beside it. fmt is compared by hand the same way:
#     cargo24.sh <side> fmt -p <crate> -- --check, places = lines that begin with "Diff in".
S=/c/strehl-scratch/impl/qf-c24; O=$S/checks
for side in head base; do
  T=/c/strehl-scratch/impl/wt/qf-c24; [ $side = base ] && T=$S/base
  # the crates' sources are touched, so "Checking" is seen for each and nothing is taken from an older run
  find $T/crates -type f -name '*.rs' -exec touch {} +
  for c in strehl-core strehl-raw strehl-cli strehl-ui; do
    bash $S/cargo24.sh $side clippy --locked --keep-going -p $c --all-targets --no-deps -- -D warnings > $O/clippy-$side-$c.log 2>&1
    e=$?; echo "clippy $side $c exit $e errors $(grep -c '^error' $O/clippy-$side-$c.log) checking $(grep -c 'Checking strehl' $O/clippy-$side-$c.log)" | tee -a $O/summary.txt
  done
done
echo "clippy24 done $(date +%H:%M:%S)" | tee -a $O/summary.txt
