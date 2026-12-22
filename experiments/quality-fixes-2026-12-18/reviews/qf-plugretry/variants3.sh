#!/usr/bin/env bash
W=/c/strehl-scratch/impl/qf-review-plugretry; R=/c/strehl-scratch/impl/wt/qf-rev3-lane
rm -rf $W/work/crates/strehl-capture
cd $R && git archive bc05f10e0 crates/strehl-capture | tar -x -C $W/work
find $W/work/crates/strehl-capture -name '*.rs' -exec touch {} +
WW='C:\strehl-scratch\impl\qf-review-plugretry'
D=$R/experiments/quality-fixes-2026-12-18/qf-plugretry
python -I $D/mutants-cameraoff.py "$WW\\work" "$WW\\logs\\variants3" "$WW\\target-work" no-floor never-cut memory-for-ever refused-end run-never-drops other-ends loss-unsaid
python -I $D/mutants-pcread.py "$WW\\work" "$WW\\logs\\variants3" "$WW\\target-work" no-limit own-clock held-lock journal-is-fault light-anyway refusal-waits
python -I $W/new/review3-variants.py "$WW\\work" "$WW\\logs\\variants3" "$WW\\target-work"
