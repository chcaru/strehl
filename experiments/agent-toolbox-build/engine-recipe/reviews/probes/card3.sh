. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until tail -1 mutbuild2.log 2>/dev/null | grep -q "^exit"; do sleep 4; done; grep -q "^exit 0" mutbuild2.log || exit 1
bash $S/target/none 2>/dev/null; U=$(ls -t $S/target/debug/deps/strehl_cli-*.exe | head -1); cd $W/crates/strehl-cli; "$U" rv_sweep --nocapture > $S/sweep.log 2>&1; cd $S
bash mine.sh bash q.sh card n1.log bash $S/mutrun2.sh none bound sum
bash mine.sh bash q.sh card n2.log bash $S/mutrun2.sh radius lift sym unnamed
bash mine.sh bash q.sh card n3.log bash $S/mutrun2.sh window-unnamed advice hash line
bash mine.sh bash q.sh card n4.log bash $S/ownrun.sh none card
