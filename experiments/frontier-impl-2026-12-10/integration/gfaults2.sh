#!/usr/bin/env bash
# Usage: gfaults2.sh <commit> <runs> <outfile>
# Builds group-check-faults at <commit> (detached), then under the GPU lock runs its three ignored
# tests together <runs> times. Returns to impl/integration at the end.
set -u
commit="$1"; runs="$2"; out="$3"
cd /c/strehl-scratch/impl/wt/integration || exit 2
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
[ -z "$(git status --porcelain)" ] || { echo "tree not clean" > "$out"; exit 2; }
git checkout -q --detach "$commit" || exit 2
echo "head $(git rev-parse HEAD)" > "$out"
cargo test --locked -p strehl-gpu --test group-check-faults --no-run >> "$out" 2>&1
echo "build exit $?" >> "$out"
L=/c/strehl-scratch/impl/locks
t="$L/queue/$(date +%Y%m%d%H%M%S)-integrate.txt"; echo integrate > "$t"
while true; do
  older=0; now=$(date +%s)
  for q in "$L"/queue/*.txt; do
    [ -e "$q" ] || continue; [ "$q" = "$t" ] && continue
    age=$(( now - $(stat -c %Y "$q") )); [ "$age" -gt 1200 ] && continue
    [[ "$(basename "$q")" < "$(basename "$t")" ]] && older=1
  done
  if [ "$older" = 0 ] && mkdir "$L/gpu.lock" 2>/dev/null; then
    echo integrate > "$L/gpu.lock/owner.txt"; rm -f "$t"; break
  fi
  sleep 30
done
for i in $(seq 1 "$runs"); do
  echo "== run $i" >> "$out"
  cargo test --locked -p strehl-gpu --test group-check-faults -- --ignored >> "$out" 2>&1
  echo "exit $?" >> "$out"
done
rm -rf "$L/gpu.lock"
git checkout -q impl/integration
echo "back on $(git rev-parse --abbrev-ref HEAD) $(git rev-parse --short HEAD)" >> "$out"
