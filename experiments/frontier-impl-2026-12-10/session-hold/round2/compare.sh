#!/bin/bash
# The whole host suite in parallel, base (60434f181) and this round (fbedcc8e3) in turn, four times
# each: how often does a_stalled_holder_is_told_truly fail on each?
set -u
s=/mnt/c/strehl-scratch/impl/session-hold/linux/linux-test.sh
for i in 1 2 3 4; do
  TARGET_DIR=/tmp/session-hold-r2/base-target bash "$s" /tmp/session-hold-r2/base /tmp/session-hold-r2/cmp-base-$i.log
  bash "$s" /tmp/session-hold-r2/src /tmp/session-hold-r2/cmp-branch-$i.log
done
for f in /tmp/session-hold-r2/cmp-*.log; do
  echo "== $f: $(grep -hE 'test result: (ok|FAILED). [1-9]' "$f") stalled: $(grep -c 'a_stalled_holder_is_told_truly ... FAILED' "$f")"
  grep -h ' ... FAILED' "$f" | sed 's/^test /   /'
done
