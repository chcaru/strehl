. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until tail -1 tests3-int.log 2>/dev/null | grep -q "^exit" && grep -q "^rows\|Traceback" win3.log 2>/dev/null; do sleep 4; done
python -B - <<'P'
p='C:/strehl-scratch/impl/wt/tb-review-engine-recipe/crates/strehl-cli/src/merge_cmd/optical-restore.rs'; b=open(p,'rb').read()
a=b'if (k.taps.iter().zip(k.taps.iter().rev())).any('; assert b.count(a)==1; open(p,'wb').write(b.replace(a,b'if false && (k.taps.iter().zip(k.taps.iter().rev())).any('))
P
bash q.sh build symbuild.log cargo test --locked --jobs 4 -p strehl-cli --test pits-whole --no-run || exit 1
bash mine.sh bash q.sh card sym3.log cargo test --locked --jobs 4 -p strehl-cli --test pits-whole cannot_be_taken
git -C $W checkout -- crates; grep -A2 "test result\|panicked" sym3.log | cut -c1-240; git -C $W status --short | head -3
