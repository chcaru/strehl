. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until tail -1 testbuild.log | grep -q "^exit"; do sleep 5; done
grep -q "^exit 0" testbuild.log || exit 1
bash q.sh card tests-lib.log cargo test --locked --jobs 4 --no-fail-fast -p strehl-cli --lib --bins
bash q.sh card tests-int.log cargo test --locked --jobs 4 --no-fail-fast -p strehl-cli --test '*' -- --test-threads 2
