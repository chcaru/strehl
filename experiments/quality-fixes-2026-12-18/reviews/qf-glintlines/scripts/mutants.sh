# point G, line T: two broken guards, each must fail the made test. Run after clippy; restores the file.
N=G:/strehl-work/qf-review-glintlines; W=C:/strehl-scratch/impl/wt/qf-review-glintlines; F=$W/crates/strehl-cli/src/merge_cmd/glint-spare.rs
until [ -s $N/log/clippy-lane.log ]; do sleep 5; done
for m in silent any-light; do
  git -C $W checkout -q -- crates/strehl-cli/src/merge_cmd/glint-spare.rs
  if [ $m = silent ]; then sed -i 's/^    let grown = glint_layer::max_filter(&line, w, h, REACH);/    let grown = vec![0f32; line.len()];/' $F; else sed -i 's/if strength\[i\] > \*best {/if g1[i] > *light {/; s/\*best = strength\[i\];/*best = g1[i];/; s/more \* (2.0 - off \/ HOLDS).clamp(0.0, 1.0)/{ let _ = (off, HOLDS); more }/' $F; fi
  touch $F; git -C $W diff --stat > $N/log/mutant-$m.diff
  bash $N/py/build.sh $N/log/mutant-$m.log -- test --locked --release --jobs 4 -p strehl-cli --lib glint_spare -- --nocapture --test-threads 1
done
git -C $W checkout -q -- crates/strehl-cli/src/merge_cmd/glint-spare.rs; touch $F; git -C $W status --short > $N/log/mutant-status.txt; echo done >> $N/log/mutant-status.txt
