. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $W/crates/strehl-cli
P=$(ls -t $S/target/debug/deps/pits_whole-*.exe | head -1); U=$(ls -t $S/target/debug/deps/strehl_cli-*.exe | head -1)
for m in "$@"; do echo "== $m"
RV_MUT=$m "$U" merge_cmd::restore_from 2>&1 | grep "FAILED$\|test result" | cut -c1-200
case $m in none) F="cannot_be_taken written_down may_be_of_another what_was_taken";; bound|sum|radius|lift|sym) F=cannot_be_taken;; unnamed) F="cannot_be_taken may_be_of_another";; window-unnamed|advice) F=may_be_of_another;; hash) F=what_was_taken;; line) F=written_down;; esac
RV_MUT=$m timeout 500 "$P" $F --test-threads 2 2>&1 | grep -A2 "FAILED$\|test result\|panicked" | cut -c1-240; done
