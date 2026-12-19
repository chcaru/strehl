#!/bin/bash
# Reviewer qf-review-hdrneg: tests, clippy and fmt on strehl-edit at the lane's
# head (plus the reviewer's ignored harness and example), debug, own target.
S=/c/strehl-scratch/impl/qf-review-hdrneg
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet flag"; exit 3; fi
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\qf-review-hdrneg\target-dbg'
export PATH="$LOCALAPPDATA/bin/NASM:$PATH"
cd /c/strehl-scratch/impl/wt/qf-review-hdrneg
unset STREHL_HDR_CURVE_NEGATIVE
cargo test --locked -p strehl-edit > $S/logs/checks-test-unset.log 2>&1; e1=$?
STREHL_HDR_CURVE_NEGATIVE=odd cargo test --locked -p strehl-edit --no-fail-fast > $S/logs/checks-test-odd.log 2>&1; e2=$?
cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings > $S/logs/checks-clippy.log 2>&1; e3=$?
cargo fmt -p strehl-edit -- --check > $S/logs/checks-fmt.log 2>&1; e4=$?
cargo check --locked -p strehl-ui --all-targets > $S/logs/checks-ui.log 2>&1; e5=$?
python scripts/check-defaults.py > $S/logs/checks-defaults.log 2>&1; e6=$?
echo "test unset $e1; test odd $e2; clippy $e3; fmt $e4; ui check $e5; check-defaults $e6" | tee $S/logs/checks-summary.txt
