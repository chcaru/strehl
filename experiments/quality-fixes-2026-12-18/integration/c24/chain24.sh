#!/usr/bin/env bash
# Candidate 24: clippy both sides, the small crates' tests (outside the lock, 6 threads), then the test builds of strehl-cli
# and strehl-ui and their runs under the lock (stage2-tests.txt). checks/summary.txt has a line for each.
S=/c/strehl-scratch/impl/qf-c24
cd $S
bash clippy24.sh
for c in strehl-core strehl-raw strehl-gpu strehl-edit strehl-plugin strehl-raw-codec strehl-capture; do
  bash tests24.sh build head $c && bash tests24.sh run head $c
done
for side in head base; do for c in strehl-cli strehl-ui; do bash tests24.sh build $side $c; done; done
python -B lane24.py stage2-tests.txt
echo "chain24 done $(date +%H:%M:%S)" | tee -a checks/summary.txt
