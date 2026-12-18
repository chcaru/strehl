#!/bin/bash
# Lane qf-gate: wait for this lane's ticket to be the oldest and the GPU lock
# free, then run the device equality tests (no timing test), then release.
set -u
LOCKS=/c/strehl-scratch/impl/locks
OUT=/c/strehl-scratch/impl/qf-gate
TICKET="$LOCKS/queue/$(date -u +%Y%m%dT%H%M%SZ)-qf-gate.txt"
echo "qf-gate device equality tests (seconds)" > "$TICKET"
echo "ticket $TICKET"
while true; do
  if [ -e "$LOCKS/quiet.flag" ]; then sleep 30; continue; fi
  oldest=$(ls "$LOCKS/queue" | sort | head -1)
  if [ "$LOCKS/queue/$oldest" = "$TICKET" ] && mkdir "$LOCKS/gpu.lock" 2>/dev/null; then
    echo qf-gate > "$LOCKS/gpu.lock/owner.txt"
    break
  fi
  sleep 30
done
echo "lock taken $(date)"
cd /c/strehl-scratch/impl/wt/qf-gate
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH" CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only
cargo test --locked -p strehl-gpu --test group-check -- --ignored --nocapture \
  the_device_group_check_is_the_cpu_group_check the_device_witness_at_given_offsets_is_the_cpus \
  an_order_change_on_the_device_is_caught the_group_check_self_test_passes \
  the_device_gain_term_group_check_is_the_cpus > "$OUT/gpu-test-1.txt" 2>&1
echo "gpu group-check tests exit $?" | tee -a "$OUT/gpu-test-1.txt"
cargo test --locked -p strehl-cli --lib -- --ignored --nocapture \
  device_measurement_bits_are_pinned_to_the_check_version device_gain_term_measurement_bits_are_pinned \
  > "$OUT/gpu-test-2.txt" 2>&1
echo "cli device pin tests exit $?" | tee -a "$OUT/gpu-test-2.txt"
rm -f "$LOCKS/gpu.lock/owner.txt"; rmdir "$LOCKS/gpu.lock"; rm -f "$TICKET"
echo "released $(date)"
