#!/usr/bin/env bash
# The three unsteady tests, base (343247a60) against lane (2cb552a1a): twelve
# rounds, each running six copies at once of one build, then of the other.
S=/c/strehl-scratch/impl/qf-review-plugretry
F=$S/logs/flakes
rm -rf $F; mkdir -p $F
exe() { ls -t $S/$1/debug/deps/strehl_capture-*.exe | head -1; }
LANE=$(exe target); BASE=$(exe target-base)
{
  echo "lane $(git -C $S/lane rev-parse HEAD) changes $(git -C $S/lane status --short | wc -l) $(basename $LANE) $(sha256sum $LANE | cut -c1-16)"
  echo "base $(git -C $S/base rev-parse HEAD) changes $(git -C $S/base status --short | wc -l) $(basename $BASE) $(sha256sum $BASE | cut -c1-16)"
} > $F/tally.txt
one() { # checkout exe log
  cd $S/$1/crates/strehl-capture || exit 9
  "$2" --exact --test-threads 6 \
    hold::tests::a_stalled_holder_is_told_truly \
    hold::tests::session::a_close_whose_host_refused_and_is_not_read_again_is_not_confirmed \
    worker::checker_tests::a_prompt_checker_is_asked_as_before > $F/$3.txt 2>&1
}
for r in $(seq 1 12); do
  if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet flag: stopped at round $r" >> $F/tally.txt; break; fi
  for k in 1 2 3 4 5 6; do one base "$BASE" base-$r-$k & done; wait
  for k in 1 2 3 4 5 6; do one lane "$LANE" lane-$r-$k & done; wait
done
for b in base lane; do
  echo "$b: $(grep -l 'test result' $F/$b-*.txt | wc -l) runs, $(grep -h '^running' $F/$b-*.txt | sort | uniq -c | tr -s ' ')" >> $F/tally.txt
  grep -h "FAILED$" $F/$b-*.txt | sort | uniq -c >> $F/tally.txt
done
cat $F/tally.txt
