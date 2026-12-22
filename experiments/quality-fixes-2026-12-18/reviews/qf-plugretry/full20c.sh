#!/usr/bin/env bash
# The whole host suite (no --lib) 20 times at a clean checkout of the lane's
# head, in the review's own target, tallied. Every test program is hashed
# before and after every run.
S=/c/strehl-scratch/impl/qf-review-plugretry
C=/c/strehl-scratch/impl/wt/qf-rev3-lane
F=$S/logs/full20c
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\qf-review-plugretry\target'
export CARGO_INCREMENTAL=0
rm -rf $F; mkdir -p $F
hash_all() { ls $S/target/debug/deps/strehl_capture*.exe $S/target/debug/examples/hold-fixture.exe 2>/dev/null | sort | xargs -r sha256sum | sha256sum | cut -c1-16; }
state() { echo "head $(git -C $C rev-parse HEAD) changes $(git -C $C status --short | wc -l)"; }
cd $C || exit 9
state > $F/tally.txt
cargo test --locked --jobs 6 -p strehl-capture --no-run > $F/build.txt 2>&1; echo "build exit=$? compiled=$(grep -c 'Compiling strehl-capture' $F/build.txt)" >> $F/tally.txt
for i in $(seq 1 20); do
  if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet flag at run $i: stopped" >> $F/tally.txt; break; fi
  before=$(hash_all); start=$(date +%s)
  cargo test --locked --jobs 6 -p strehl-capture -- --test-threads 6 > $F/run-$i.txt 2>&1; code=$?
  echo "run $i: exit=$code $(($(date +%s)-start)) s; $(grep -h 'test result' $F/run-$i.txt | awk '{p+=$4;f+=$6;g+=$8} END {print p" passed "f" failed "g" ignored"}') compiled=$(grep -c 'Compiling strehl-capture' $F/run-$i.txt) lock=$(ls /c/strehl-scratch/impl/locks | grep -c gpu.lock) hash $before -> $(hash_all)" >> $F/tally.txt
done
state >> $F/tally.txt
grep -h "FAILED$" $F/run-*.txt | sort | uniq -c > $F/failures.txt
echo DONE >> $F/tally.txt
cat $F/tally.txt $F/failures.txt
