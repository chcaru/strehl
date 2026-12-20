#!/usr/bin/env bash
# Candidate 22 (copy of checks21.sh): the checks of every crate the merges touched (strehl-raw-codec, strehl-raw, strehl-core,
# strehl-gpu, strehl-cli, strehl-ui). One target folder, c20/target, for the candidate and the base worktree.
# Waits while quiet.flag exists. CARGO_BUILD_JOBS=8 (the root's brief). No STREHL_* inherited.
#   checks20.sh <worktree> <label> [phase...]
# phases: codec raw core gpu gpu-device cli cli-gain cli-gainoff cli-cutoff ui ui-multi clippy fmt defaults
# (gpu runs the device tests: only under the GPU lock, which the caller takes.)
set -u
wt="$1"; label="$2"; shift 2
phases="${*:-codec raw core cli ui ui-multi clippy fmt defaults}"
out="/c/strehl-scratch/impl/integration/c22/$label"
mkdir -p "$out"
cd "$wt" || exit 2
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\integration\c20\target'
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
git rev-parse HEAD > "$out/head.txt"
run() { # name, command...
  local name="$1"; shift
  if [ "${C22_UNDER_FLAG:-}" != 1 ]; then while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done; fi
  echo "== $name: $* ($(date))" >> "$out/progress.log"
  "$@" > "$out/$name.log" 2>&1
  local ec=$?
  echo "$ec" > "$out/$name.exit"
  echo "   exit $ec ($(date))" >> "$out/progress.log"
}
for p in $phases; do
  case "$p" in
    codec) run test-codec cargo test --locked -p strehl-raw-codec --no-fail-fast ;;
    raw) run test-raw cargo test --locked -p strehl-raw --no-fail-fast ;;
    core) run test-core cargo test --locked -p strehl-core --no-fail-fast ;;
    gpu) run test-gpu cargo test --locked -p strehl-gpu --no-fail-fast ;;
    gpu-device) run test-gpu-device cargo test --locked -p strehl-gpu --test group-check -- --ignored --skip full_size_group_check_timing ;;
    gpu-ignored) run test-gpu-ignored cargo test --locked -p strehl-gpu --no-fail-fast -- --ignored --skip timing ;;
    gpu-faults) run test-gpu-faults cargo test --locked -p strehl-gpu --test group-check-faults -- --ignored --test-threads=1 ;;
    cli-device) run test-cli-device cargo test --locked -p strehl-cli --features gpu --lib -- --ignored device_measurement_bits device_gain_term ;;
    cli) run test-cli cargo test --locked -p strehl-cli --lib --bins --tests --no-fail-fast ;;
    cli-gain) run test-cli-gain env STREHL_GROUP_CHECK_GAIN=on \
                cargo test --locked -p strehl-cli --lib --bins --tests --no-fail-fast ;;
    cli-gainoff) run test-cli-gainoff env STREHL_GROUP_CHECK_GAIN=off \
                cargo test --locked -p strehl-cli --lib --bins --tests --no-fail-fast ;;
    cli-cutoff) run test-cli-cutoff env STREHL_RESTORE_STEADY_CUTOFF=on \
                cargo test --locked -p strehl-cli --lib --bins --tests --no-fail-fast ;;
    cli-hueoff) run test-cli-hueoff env STREHL_HIGHLIGHT_PINNED_HUE=off \
                cargo test --locked -p strehl-cli --lib --bins --tests --no-fail-fast ;;
    cli-huelift) run test-cli-huelift env STREHL_HIGHLIGHT_PINNED_HUE=lift \
                cargo test --locked -p strehl-cli --lib --bins --tests --no-fail-fast ;;
    cli-norun) run test-cli-norun cargo test --locked -p strehl-cli --no-run ;;
    ui) run test-ui cargo test --locked -p strehl-ui --no-fail-fast ;;
    ui-multi) run test-ui-multi cargo test --locked -p strehl-ui --features multi-stack --no-fail-fast ;;
    clippy)
      for c in strehl-raw-codec strehl-raw strehl-core strehl-gpu strehl-cli strehl-ui; do
        run "clippy-$c" cargo clippy --locked -p "$c" --all-targets --no-deps -- -D warnings
      done
      run clippy-strehl-ui-multi cargo clippy --locked -p strehl-ui --features multi-stack --all-targets --no-deps -- -D warnings ;;
    fmt)
      for c in strehl-raw-codec strehl-raw strehl-core strehl-gpu strehl-cli strehl-ui; do
        run "fmt-$c" cargo fmt -p "$c" -- --check
      done ;;
    defaults) run check-defaults python scripts/check-defaults.py ;;
  esac
done
echo "DONE $(date)" >> "$out/progress.log"
