#!/usr/bin/env bash
W=/c/strehl-scratch/impl/wt/qf-review-keyarea/crates/strehl-edit/src
cp /c/strehl-scratch/impl/qf-review-keyarea/probe-tests.rs $W/qf-review-probe.rs
cp $W/key-areas.rs /c/strehl-scratch/impl/qf-review-keyarea/key-areas.rs.keep
printf '\n#[cfg(test)]\n#[path = "qf-review-probe.rs"]\nmod review_probe;\n' >> $W/key-areas.rs
cd /c/strehl-scratch/impl/qf-review-keyarea
./cargo.sh test --locked -p strehl-edit --lib -- --nocapture --test-threads 1 review_probe > log/probe.txt 2>&1; echo "exit $?"
cp key-areas.rs.keep $W/key-areas.rs; touch $W/key-areas.rs; rm $W/qf-review-probe.rs
grep -v "^warning\|Compiling" log/probe.txt | tail -60
cd /c/strehl-scratch/impl/wt/qf-review-keyarea && git status --short
