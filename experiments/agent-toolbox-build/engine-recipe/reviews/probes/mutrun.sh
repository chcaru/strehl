. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $W/crates/strehl-cli
P=$(ls -t $S/target/debug/deps/pits_whole-*.exe | head -1)
for m in "$@"; do echo "== $m"; RV_MUT=$m timeout 500 "$P" cannot_be_taken written_down --test-threads 2 2>&1 | grep -A3 "FAILED\|test result\|panicked" | cut -c1-260; done
