#!/usr/bin/env bash
# The timing tests that failed once or twice in the 20 runs: the lane's head
# against its parent of this round (2cb552a1a), in turns, six copies at once.
W=/c/strehl-scratch/impl/qf-review-plugretry; L=$W/logs/flakes3; mkdir -p $L
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\qf-review-plugretry\target-work' CARGO_INCREMENTAL=0
build() { (cd $1 && cargo test --locked --jobs 6 -p strehl-capture --lib --no-run 2>&1 | tee $L/build-$2.txt | grep -oE 'deps[\\/]strehl_capture-[0-9a-f]+\.exe' | tail -1 | tr '\\' '/'); }
P=$W/target-work/debug/$(build $W/work-parent parent)
cp $P $W/target-work/debug/deps/flakes-parent.exe
A=$W/target/debug/deps/strehl_capture-6e203189727e7d6f.exe
T="worker::checker_tests::a_late_verdict_retakes_its_own_plane_and_late_ones_at_the_end_are_recorded worker::checker_tests::a_checker_killed_in_a_long_stack_is_still_given_up_on worker::checker_tests::ten_percent_more_load_never_turns_error_correction_off"
for round in $(seq 1 ${1:-12}); do
  for which in parent lane; do
    [ $which = parent ] && { E=$W/target-work/debug/deps/flakes-parent.exe; D=$W/work-parent; } || { E=$A; D=/c/strehl-scratch/impl/wt/qf-rev3-lane; }
    cd $D/crates/strehl-capture
    for c in 1 2 3 4 5 6; do $E --test-threads 3 --exact $T > $L/$which-$round-$c.txt 2>&1 & done
    wait
  done
done
for which in parent lane; do
  echo "$which: runs $(ls $L/$which-*-*.txt | wc -l), complete $(cat $L/$which-*-*.txt | grep -c '^test result')"
  cat $L/$which-*-*.txt | grep 'FAILED$' | sort | uniq -c
done
