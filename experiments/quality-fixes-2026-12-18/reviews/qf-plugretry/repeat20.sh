#!/usr/bin/env bash
# Runs the lane's 15 new tests 20 times in the scratch lane copy (already built), and tallies.
S=/c/strehl-scratch/impl/qf-review-plugretry
out=$S/logs/repeat20
mkdir -p $out
for i in $(seq 1 20); do
  if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet flag at run $i: stopped"; break; fi
  bash $S/run-tests.sh lane repeat20/run-$i power::retry_tests worker::plugretry_tests > $out/summary-$i.txt 2>&1
  echo "run $i: $(grep -h 'test result' $S/logs/repeat20/run-$i.txt | tail -1) $(grep -h '^exit=' $S/logs/repeat20/run-$i.txt)"
done | tee $out/tally.txt
grep -h "FAILED$" $S/logs/repeat20/run-*.txt | sort | uniq -c
