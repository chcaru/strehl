#!/usr/bin/env bash
# qf-depthwin: when build <name> has finished with exit 0, run a batch.
#   after-build.sh <name> <batch>
set -u
S=/c/strehl-scratch/impl/qf-depthwin2
until grep -q '^release build exit' "$S/logs/build-$1.log" 2>/dev/null; do sleep 20; done
grep -q '^release build exit 0' "$S/logs/build-$1.log" || { echo "build failed"; exit 3; }
until [ -f "$S/builds/$1/sha256.txt" ]; do sleep 5; done
cd "$S" && python -I scripts/arms.py "$2" > "${2%.txt}.out" 2>&1; echo "batch exit $?"
