#!/usr/bin/env bash
# As flakes3.sh, heavier: eighteen copies at once of the three checker tests,
# with a file-writing load beside them, the parent and the lane in turns, once
# the 20 suite runs are over.
W=/c/strehl-scratch/impl/qf-review-plugretry; L=$W/logs/flakes4; mkdir -p $L
until grep -q "^run 20:" $W/logs/full20c/tally.txt; do sleep 5; done
A=$W/target/debug/deps/strehl_capture-6e203189727e7d6f.exe
T="worker::checker_tests::a_late_verdict_retakes_its_own_plane_and_late_ones_at_the_end_are_recorded worker::checker_tests::a_checker_killed_in_a_long_stack_is_still_given_up_on worker::checker_tests::ten_percent_more_load_never_turns_error_correction_off"
touch $L/busy
for k in 1 2 3 4; do ( while [ -e $L/busy ]; do dd if=/dev/zero of=$L/load-$k.bin bs=1M count=256 conv=fsync 2>/dev/null; done; rm -f $L/load-$k.bin ) & done
for round in 1 2 3 4 5 6; do
  for which in parent lane; do
    [ $which = parent ] && { E=$W/target-work/debug/deps/flakes-parent.exe; D=$W/work-parent; } || { E=$A; D=/c/strehl-scratch/impl/wt/qf-rev3-lane; }
    cd $D/crates/strehl-capture; p=()
    for c in $(seq 1 18); do $E --test-threads 3 --exact $T > $L/$which-$round-$c.txt 2>&1 & p+=($!); done
    wait "${p[@]}"
  done
done
rm $L/busy; wait
for which in parent lane; do
  echo "$which: runs $(ls $L/$which-*-*.txt | wc -l), complete $(cat $L/$which-*-*.txt | grep -c '^test result')"
  cat $L/$which-*-*.txt | grep 'FAILED$' | sort | uniq -c
done
