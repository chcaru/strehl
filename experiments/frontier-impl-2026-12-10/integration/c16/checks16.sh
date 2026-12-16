#!/usr/bin/env bash
# Candidate 16 (copy of c15/checks15.sh; waits out quiet.flag before each phase, and starts no phase from 02:00 until the rig night's flag has come and gone).
# Usage: checks15.sh <label> [phase...]
# phases: build cli ui core raw cap capnd clippy fmt  (default: all)
# Logs go to C:/strehl-scratch/impl/integration/<label>/, one file per check,
# with the exit code captured before any filter in <name>.exit.
set -u
label="$1"; shift
phases="${*:-build core raw cap capnd ui cli clippy fmt}"
out="/c/strehl-scratch/impl/integration/$label"
mkdir -p "$out"
cd /c/strehl-scratch/impl/wt/integration || exit 2
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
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

run() { # name, command...
  local name="$1"; shift
  echo "== $name: $* ($(date))" >> "$out/progress.log"
  "$@" > "$out/$name.log" 2>&1
  local ec=$?
  echo "$ec" > "$out/$name.exit"
  echo "   exit $ec ($(date))" >> "$out/progress.log"
}

# The rig night: quiet.flag exists from about 02:15 until the rig is done. Wait it out before each phase;
# from 02:00 start nothing until the flag has been seen and is gone again (or 03:30 passes without it).
FLAG=/c/strehl-scratch/impl/locks/quiet.flag
seen="$out/flag-seen-gone"
quiet_wait() {
  local hm
  hm=$(date +%H%M)
  if [ ! -e "$seen" ] && [ "$hm" -ge 0200 ] && [ "$hm" -lt 0800 ]; then
    echo "   waiting for the rig's flag to come and go ($(date))" >> "$out/progress.log"
    while [ ! -e "$FLAG" ] && [ "$(date +%H%M)" -lt 0330 ]; do sleep 30; done
  fi
  if [ -e "$FLAG" ]; then
    echo "   quiet.flag present, waiting ($(date))" >> "$out/progress.log"
    while [ -e "$FLAG" ]; do sleep 30; done
    touch "$seen"
    echo "   quiet.flag gone ($(date))" >> "$out/progress.log"
  fi
}

for p in $phases; do
  quiet_wait
  case "$p" in
    build)
      for c in strehl-edit strehl-capture strehl-ui strehl-cli; do
        run "build-$c" cargo test --locked -p "$c" --no-run
      done
      run build-strehl-capture-nd cargo test --locked -p strehl-capture --no-default-features --no-run
      run build-strehl-capture-nd-bins cargo build --locked -p strehl-capture --no-default-features --bins
      ;;
    core) run test-strehl-core cargo test --locked -p strehl-core --no-fail-fast ;;
    gpu) acquire; run test-strehl-gpu cargo test --locked -p strehl-gpu --no-fail-fast; release ;;
    gpuign) acquire; run test-strehl-gpu-ignored cargo test --locked -p strehl-gpu --no-fail-fast -- --ignored; release ;;
    edit) run test-strehl-edit cargo test --locked -p strehl-edit --no-fail-fast ;;
    raw) run test-strehl-raw cargo test --locked -p strehl-raw --no-fail-fast ;;
    cap) run test-strehl-capture cargo test --locked -p strehl-capture --no-fail-fast ;;
    capnd) run test-strehl-capture-nd cargo test --locked -p strehl-capture --no-default-features --no-fail-fast ;;
    ui) acquire; run test-strehl-ui cargo test --locked -p strehl-ui --no-fail-fast; release ;;
    cli) acquire; run test-strehl-cli cargo test --locked -p strehl-cli --lib --bins --tests --no-fail-fast; release; run test-strehl-cli-doc cargo test --locked -p strehl-cli --doc --no-fail-fast ;;
    clilib) acquire; run test-strehl-cli-lib cargo test --locked -p strehl-cli --lib --bins --no-fail-fast; release ;;
    clippy)
      for c in strehl-core strehl-raw strehl-edit strehl-gpu strehl-capture strehl-ui strehl-cli; do
        run "clippy-$c" cargo clippy --locked -p "$c" --all-targets --no-deps -- -D warnings
      done
      run clippy-strehl-capture-nd cargo clippy --locked -p strehl-capture --no-default-features --all-targets --no-deps -- -D warnings
      ;;
    fmt)
      for c in strehl-core strehl-raw strehl-edit strehl-gpu strehl-capture strehl-ui strehl-cli; do
        run "fmt-$c" cargo fmt -p "$c" -- --check
      done
      ;;
  esac
done
echo "DONE $(date)" >> "$out/progress.log"
