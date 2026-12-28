. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $W/crates/strehl-cli
P=$(ls -t $S/target/debug/deps/pits_whole-*.exe | head -1)
echo "== $1 $2"; export RV_MUT=$1; [ "$2" = card ] && export PITS_WHOLE_CARD=1; "$P" given_its_own --include-ignored 2>&1 | grep -A3 "test result\|panicked" | cut -c1-260
