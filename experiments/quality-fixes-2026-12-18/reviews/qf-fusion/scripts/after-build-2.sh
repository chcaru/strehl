#!/usr/bin/env bash
# qf-review-fusion: when build-2 has finished with exit 0, freeze its binary as builds/rv2 and run batch w3.
set -u
S=/c/strehl-scratch/impl/qf-review-fusion
until grep -q '^release build exit' "$S/build-2.log" 2>/dev/null; do sleep 30; done
grep -q '^release build exit 0' "$S/build-2.log" || { echo "build failed"; exit 3; }
mkdir -p "$S/builds/rv2"
cp /c/strehl-scratch/impl/wt/qf-review-fusion/target/release/strehl.exe "$S/builds/rv2/strehl-cli.exe"
python -I "$S/scripts/sha.py" "$S/builds/rv2/strehl-cli.exe" > "$S/builds/rv2/sha256.txt"
"$S/builds/rv2/strehl-cli.exe" --version >> "$S/builds/rv2/sha256.txt" 2>&1
python -I "$S/scripts/arms.py" "$S/scripts/w3.txt" > "$S/w3.out" 2>&1; echo "w3 exit $?"
