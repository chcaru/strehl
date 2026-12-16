#!/bin/bash
# Session-hold round 2, final commit fbedcc8e3 on Linux: the host tests serially and in parallel,
# then the Pi payload's cross-build.
set -u
bash /mnt/c/strehl-scratch/impl/session-hold/linux/prep.sh /mnt/c/strehl-scratch/impl/session-hold/linux/src-fbedcc8e3.tar
s=/mnt/c/strehl-scratch/impl/session-hold/linux/linux-test.sh
src=/tmp/session-hold-r2/src
bash "$s" "$src" /tmp/session-hold-r2/final-serial.log -- --test-threads=1
bash "$s" "$src" /tmp/session-hold-r2/final-parallel-1.log
bash "$s" "$src" /tmp/session-hold-r2/final-parallel-2.log
bash /tmp/session-hold-r2/cross-build.sh "$src" /tmp/session-hold-r2/final-cross.log
for f in /tmp/session-hold-r2/final-*.log; do
  echo "== $f"
  grep -hE 'Compiling strehl-capture|test result: ok. [1-9]|test result: FAILED|FAILED|^exit|^warning' "$f"
done
sha256sum "$src/target/wsl-cross/aarch64-unknown-linux-gnu/release/strehl-capture-headless" \
  "$src/target/wsl-cross/aarch64-unknown-linux-gnu/release/strehl-sony-ptp"
