#!/usr/bin/env bash
# Candidate 17, check B (a copy of c16/checks16.sh). One target folder for the package and the suites
# (c17/target). Before each phase: wait while quiet.flag exists; CARGO_BUILD_JOBS 8 while the idle probe shows the
# owner away (idle_s >= 300, wow=0), else 4.
# Usage: checks17.sh <label> [phase...]
# phases: build edit cap ui cli clippy fmt  (default: all)
# Logs go to C:/strehl-scratch/impl/integration/<label>/, one file per check, with the exit code captured before any
# filter in <name>.exit.
set -u
label="$1"; shift
phases="${*:-build edit cap ui cli clippy fmt}"
out="/c/strehl-scratch/impl/integration/$label"
mkdir -p "$out"
cd /c/strehl-scratch/impl/wt/integration || exit 2
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\integration\c17\target'
export CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
git rev-parse HEAD > "$out/head.txt"

LOCKS=/c/strehl-scratch/impl/locks
ticket=""
acquire() {
  ticket="$LOCKS/queue/$(date +%Y%m%d%H%M%S)-integrate.txt"
  echo integrate > "$ticket"
  while true; do
    older=0
    now=$(date +%s)
    for t in "$LOCKS"/queue/*.txt; do
      [ -e "$t" ] || continue
      [ "$t" = "$ticket" ] && continue
      age=$(( now - $(stat -c %Y "$t") ))
      [ "$age" -gt 1200 ] && continue
      if [[ "$(basename "$t")" < "$(basename "$ticket")" ]]; then older=1; fi
    done
    if [ "$older" = 0 ] && mkdir "$LOCKS/gpu.lock" 2>/dev/null; then
      echo integrate > "$LOCKS/gpu.lock/owner.txt"
      rm -f "$ticket"; ticket=""; held=1
      echo "lock taken $(date)" >> "$out/lock.log"
      return 0
    fi
    sleep 30
  done
}
held=0
release() { rm -rf "$LOCKS/gpu.lock"; held=0; echo "lock released $(date)" >> "$out/lock.log"; }
cleanup() { [ -n "$ticket" ] && rm -f "$ticket"; if [ "$held" = 1 ]; then release; fi; }
trap cleanup EXIT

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

FLAG=/c/strehl-scratch/impl/locks/quiet.flag
quiet_wait() {
  if [ -e "$FLAG" ]; then
    echo "   quiet.flag present, waiting ($(date))" >> "$out/progress.log"
    while [ -e "$FLAG" ]; do sleep 30; done
    echo "   quiet.flag gone ($(date))" >> "$out/progress.log"
  fi
}

for p in $phases; do
  quiet_wait
  jobs_now
  case "$p" in
    build)
      for c in strehl-edit strehl-capture strehl-ui strehl-cli; do
        run "build-$c" cargo test --locked -p "$c" --no-run
      done
      ;;
    edit) run test-strehl-edit cargo test --locked -p strehl-edit --no-fail-fast ;;
    cap) run test-strehl-capture cargo test --locked -p strehl-capture --no-fail-fast ;;
    capnd) run test-strehl-capture-nd cargo test --locked -p strehl-capture --no-default-features --no-fail-fast ;;
    ui) acquire; run test-strehl-ui cargo test --locked -p strehl-ui --no-fail-fast; release ;;
    cli) acquire; run test-strehl-cli cargo test --locked -p strehl-cli --lib --bins --tests --no-fail-fast; release ;;
    clippy)
      # strehl-capture joined with impl/hold-close (the second pass, after the root's word).
      for c in strehl-edit strehl-ui strehl-cli strehl-capture; do
        run "clippy-$c" cargo clippy --locked -p "$c" --all-targets --no-deps -- -D warnings
      done
      run clippy-strehl-capture-nd cargo clippy --locked -p strehl-capture --no-default-features --all-targets --no-deps -- -D warnings
      ;;
    fmt)
      for c in strehl-edit strehl-ui strehl-cli strehl-capture; do
        run "fmt-$c" cargo fmt -p "$c" -- --check
      done
      ;;
  esac
done
echo "DONE $(date)" >> "$out/progress.log"
