#!/usr/bin/env bash
# qf-veilbuild, line 7 on form 6: the step with no brightness difference changes only within noise (the unit test
# a_depth_step_with_no_brightness_step_is_left_alone: every 16 px block's mean change within the frames' 2 DN noise).
# First the gate made to fail: the same test on the dark-near plant (near 200 against far 1000, a real veil to cure)
# must fail; then the test as written must pass. Run only with no render running.
set -u
S=/c/strehl-scratch/impl/qf-veilseam
W=/c/strehl-scratch/impl/wt/qf-veilseam
F=crates/strehl-core/src/pyramid-veil-seam.rs
cd "$W" || exit 2
tasklist //FI "IMAGENAME eq strehl-cli.exe" | grep -q strehl-cli && { echo "a render is running: no test"; exit 7; }
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\qf-veilseam\target-clippy' CARGO_BUILD_JOBS=4
cp $F $S/line7-source.rs
sed -i 's/let (frames, _) = plant(23, 7, 600.0, true);/let (frames, _) = plant(23, 7, 200.0, false);/' $F
grep -c "plant(23, 7, 200.0, false)" $F
cargo test --locked -p strehl-core --lib veil_seam::tests::a_depth_step_with_no_brightness -- --nocapture \
  > $S/logs/line7-made-to-fail.log 2>&1
echo "made to fail: exit $? (expect 101)"
grep -E "Compiling strehl-core|no brightness step|test result|changed by" $S/logs/line7-made-to-fail.log
cp $S/line7-source.rs $F && cmp $S/line7-source.rs $F && echo "source restored"
cargo test --locked -p strehl-core --lib veil_seam -- --nocapture > $S/logs/line7.log 2>&1
echo "as written: exit $? (expect 0)"
grep -E "Compiling strehl-core|no brightness step|test result" $S/logs/line7.log
