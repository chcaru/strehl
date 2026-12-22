#!/usr/bin/env bash
# The last measurements of the review: its tests on the lane's code, then the
# whole suite with the fix shape, then its own three variants on the whole suite.
W=/c/strehl-scratch/impl/qf-review-plugretry; S=$W/work/crates/strehl-capture/src; cd $W
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\qf-review-plugretry\target-work' CARGO_INCREMENTAL=0
python -I new/review3.patch.py work new new/main-capture-host.rs || exit 1
cp $S/worker.rs worker.lane; cp $S/session.rs session.lane
bash work-tests.sh r3-lane review3_ --nocapture > /dev/null
python -I new/review3-suggested-fix.py work || exit 1
(cd work && cargo test --locked --jobs 6 -p strehl-capture -- --test-threads 6 > ../logs/r3-fixed.txt 2>&1; echo "exit=$?" >> ../logs/r3-fixed.txt)
cp worker.lane $S/worker.rs; cp session.lane $S/session.rs
python -I new/review3-variants.py 'C:\strehl-scratch\impl\qf-review-plugretry\work' 'C:\strehl-scratch\impl\qf-review-plugretry\logs\variants3' 'C:\strehl-scratch\impl\qf-review-plugretry\target-work'
echo done
