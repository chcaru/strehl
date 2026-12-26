# mend 1's probe: the merge holds the line's green but three times its red, which no shot shows; does the guard keep the red?
N=G:/strehl-work/qf-review-glintlines; W=C:/strehl-scratch/impl/wt/qf-review-glintlines; F=$W/crates/strehl-cli/src/merge_cmd/glint-spare.rs
until [ -s $N/log/mutant-status.txt ]; do sleep 5; done
cp $N/temp/red-spare.rs $F
bash $N/py/build.sh $N/log/red.log -- test --locked --release --jobs 4 -p strehl-cli --lib glint_spare -- --nocapture --test-threads 1
git -C $W checkout -q -- crates/strehl-cli/src/merge_cmd/glint-spare.rs; touch $F
