#!/usr/bin/env bash
# usage: run-tests.sh <checkout name> <log name> [test filter...]
# Runs the host crate's lib tests in a scratch checkout, into the review's own target.
set -u
name="$1"; log="$2"; shift 2
root=/c/strehl-scratch/impl/qf-review-plugretry
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet flag: not started"; exit 99; fi
free=$(df -BG /c | tail -1 | awk '{print $4}' | tr -d G)
if [ "$free" -lt 112 ]; then echo "only ${free} GB free: not started"; exit 98; fi
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\qf-review-plugretry\target'
export CARGO_INCREMENTAL=0
cd "$root/$name" || exit 97
mkdir -p "$root/logs"
start=$(date +%s)
cargo test --locked --jobs 6 -p strehl-capture --lib -- --test-threads 6 "$@" > "$root/logs/$log.txt" 2>&1
code=$?
end=$(date +%s)
echo "exit=$code seconds=$((end-start)) free_gb=$free" | tee -a "$root/logs/$log.txt"
grep -E "Compiling strehl-capture|test result:|^test .*(FAILED|ok)$|panicked" "$root/logs/$log.txt" | head -80
