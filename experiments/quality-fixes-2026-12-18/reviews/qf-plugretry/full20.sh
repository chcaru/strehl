#!/usr/bin/env bash
# The whole host suite 20 times at the lane's clean head, in the review's own
# target, tallied. The test program is hashed before and after every run.
S=/c/strehl-scratch/impl/qf-review-plugretry
F=$S/logs/full20
mkdir -p $F
exe() { sha256sum $(grep -h 'Running unittests' $F/run-1.txt | grep -o 'strehl_capture-[0-9a-f]*' | sed "s|^|$S/target/debug/deps/|;s|$|.exe|") | cut -c1-16; }
touch $S/lane/crates/strehl-capture/src/lib.rs
{
  echo "head $(git -C $S/lane rev-parse HEAD) changes $(git -C $S/lane status --short | wc -l)"
  for i in $(seq 1 20); do
    if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet flag at run $i: stopped"; break; fi
    before=none; [ $i -gt 1 ] && before=$(exe)
    bash $S/run-tests.sh lane full20/run-$i > /dev/null 2>&1
    echo "run $i: $(grep -h 'test result' $F/run-$i.txt | tail -1) $(grep -h '^exit=' $F/run-$i.txt) compiled=$(grep -c 'Compiling strehl-capture' $F/run-$i.txt) exe $before -> $(exe)"
  done
  echo "head $(git -C $S/lane rev-parse HEAD) changes $(git -C $S/lane status --short | wc -l)"
} > $F/tally.txt
grep -h "FAILED$" $F/run-*.txt | sort | uniq -c > $F/failures.txt
echo FULL20-DONE >> $F/tally.txt
