. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until tail -1 rel2.log | grep -q "^exit"; do sleep 4; done; grep -q "^exit 0" rel2.log || exit 1
ls $W/crates/strehl-cli/tests/data | wc -l
bash q.sh build testbuild2.log cargo test --locked --jobs 4 -p strehl-cli --lib --bins --tests --no-run || exit 1
bash mine.sh bash q.sh card tests2-lib.log cargo test --locked --jobs 4 --no-fail-fast -p strehl-cli --lib --bins
bash mine.sh bash q.sh card tests2-int.log cargo test --locked --jobs 4 --no-fail-fast -p strehl-cli --test '*' -- --test-threads 2
grep "test result\|FAILED\|^exit" tests2-*.log
python -B mutate2.py && bash q.sh build mutbuild2.log cargo test --locked --jobs 4 -p strehl-cli --lib --test pits-whole --no-run; tail -3 mutbuild2.log
