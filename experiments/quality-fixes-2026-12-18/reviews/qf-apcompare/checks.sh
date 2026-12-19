#!/usr/bin/env bash
# The review's final checks, one after another; each cargo.sh log ends with its exit code.
S=/c/strehl-scratch/impl/qf-review-apcompare
sum=$S/logs/checks.txt
: > $sum
run() { bash $S/cargo.sh "$@"; echo "$1 exit $?" >> $sum; }
run fin-cli-apc test --locked -p strehl-cli --lib -- aperture_check_cmd
cd /c/strehl-scratch/impl/wt/qf-review-apcompare
rustfmt --check --edition 2024 crates/strehl-cli/src/aperture-check-cmd.rs crates/strehl-cli/src/aperture-check-cmd-tests.rs > $S/logs/fin-rustfmt.log 2>&1
echo "fin-rustfmt exit $?" >> $sum
run fin-cli-clippy clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings
run fin-ui-tests test --locked -p strehl-ui
run fin-ui-clippy clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings
run fin-ui-fmt fmt -p strehl-ui -- --check
echo done >> $sum
