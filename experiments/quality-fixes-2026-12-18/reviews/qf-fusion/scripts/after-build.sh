#!/usr/bin/env bash
# qf-review-fusion: when build-1 has finished with exit 0, freeze its binary as builds/rv1 and run batches 1 and 2.
set -u
S=/c/strehl-scratch/impl/qf-review-fusion
until grep -q '^release build exit' "$S/build-1.log" 2>/dev/null; do sleep 30; done
grep -q '^release build exit 0' "$S/build-1.log" || { echo "build failed"; exit 3; }
mkdir -p "$S/builds/rv1"
cp /c/strehl-scratch/impl/wt/qf-review-fusion/target/release/strehl.exe "$S/builds/rv1/strehl-cli.exe"
python -I "$S/scripts/sha.py" "$S/builds/rv1/strehl-cli.exe" > "$S/builds/rv1/sha256.txt"
"$S/builds/rv1/strehl-cli.exe" --version >> "$S/builds/rv1/sha256.txt" 2>&1
python -I "$S/scripts/arms.py" "$S/scripts/b1.txt" > "$S/b1.out" 2>&1; echo "b1 exit $?"
python -I "$S/scripts/arms.py" "$S/scripts/b2.txt" > "$S/b2.out" 2>&1; echo "b2 exit $?"
