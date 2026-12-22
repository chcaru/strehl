#!/usr/bin/env bash
# usage: work-tests.sh <log name> [test arguments...]
# Runs lib tests of the review's scratch copy of the lane's head, in a target
# folder of its own (the 20 suite runs have theirs).
S=/c/strehl-scratch/impl/qf-review-plugretry
log=$S/logs/$1.txt; shift
[ -e /c/strehl-scratch/impl/locks/quiet.flag ] && { echo "quiet flag: not started"; exit 99; }
free=$(df -BG /c | tail -1 | awk '{print $4}' | tr -d G)
[ "$free" -lt 112 ] && { echo "only ${free} GB free: not started"; exit 98; }
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\qf-review-plugretry\target-work'
export CARGO_INCREMENTAL=0
cd $S/work || exit 97
start=$(date +%s)
cargo test --locked --jobs 6 -p strehl-capture --lib -- --test-threads 6 "$@" > "$log" 2>&1
code=$?
echo "exit=$code seconds=$(($(date +%s)-start))" | tee -a "$log"
grep -E "^error|Compiling strehl-capture|test result:|FAILED$|REVIEW3|panicked" "$log" | cut -c1-900 | head -90
