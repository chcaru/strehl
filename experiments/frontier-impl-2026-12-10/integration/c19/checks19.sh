#!/usr/bin/env bash
# Candidate 19, step 1: the strehl-ui checks (only strehl-ui and scripts/check-defaults.py changed since candidate 18).
# One target folder, c19/target. Waits while quiet.flag exists; 8 jobs while the owner is away, else 4.
#   checks19.sh <label> [phase...]   phases: on off multi clippy clippy-multi fmt
set -u
label="$1"; shift
phases="${*:-on off multi clippy clippy-multi fmt}"
out="/c/strehl-scratch/impl/integration/$label"
mkdir -p "$out"
cd /c/strehl-scratch/impl/wt/integration || exit 2
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\integration\c19\target'
export CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
git rev-parse HEAD > "$out/head.txt"
jobs_now() {
  local line s w
  line=$(powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\root\idle.ps1' | tr -d '\r')
  s=$(echo "$line" | sed -n 's/.*idle_s=\([0-9,]*\).*/\1/p' | tr -d ,)
  w=$(echo "$line" | sed -n 's/.*wow=\([0-9]*\).*/\1/p')
  if [ -n "$s" ] && [ "$s" -ge 300 ] && [ "$w" = 0 ]; then export CARGO_BUILD_JOBS=8; else export CARGO_BUILD_JOBS=4; fi
  echo "   idle: $line -> CARGO_BUILD_JOBS=$CARGO_BUILD_JOBS" >> "$out/progress.log"
}
run() { # name, command...
  local name="$1"; shift
  echo "== $name: $* ($(date))" >> "$out/progress.log"
  "$@" > "$out/$name.log" 2>&1
  local ec=$?
  echo "$ec" > "$out/$name.exit"
  echo "   exit $ec ($(date))" >> "$out/progress.log"
}
for p in $phases; do
  while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
  jobs_now
  case "$p" in
    on) run test-ui-on cargo test --locked -p strehl-ui --no-fail-fast ;;
    off) run test-ui-off env STREHL_CAP_WORDS=off STREHL_REQUEST_QUEUE=off STREHL_HOLD_LEAVING=off \
           cargo test --locked -p strehl-ui --no-fail-fast ;;
    multi) run test-ui-multi cargo test --locked -p strehl-ui --features multi-stack --no-fail-fast ;;
    clippy) run clippy-ui cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings ;;
    clippy-multi) run clippy-ui-multi cargo clippy --locked -p strehl-ui --features multi-stack --all-targets --no-deps -- -D warnings ;;
    fmt) run fmt-ui cargo fmt -p strehl-ui -- --check ;;
  esac
done
echo "DONE $(date)" >> "$out/progress.log"
