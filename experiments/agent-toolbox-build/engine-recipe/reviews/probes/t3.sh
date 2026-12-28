. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
bash q.sh build pair-main.log bash $S/pair.sh e5c4661d1 || exit 1
bash q.sh build pair-head.log bash $S/pair.sh dd47e97d3 || exit 1
cd $W; git ls-tree -r --name-only dd47e97d3 > $S/tree3; { grep "\.rs$" $S/tree3; grep -Fxf $S/tree3 $S/n3; tr -d '\r' < $S/need.txt | grep -Fxf $S/tree3; } | sort -u | while read f; do [ -e "$f" ] || echo "$f"; done > $S/n5; git checkout --ignore-skip-worktree-bits dd47e97d3 --pathspec-from-file=$S/n5; git status --short | head -3; cd $S
bash q.sh build testbuild3.log cargo test --locked --jobs 4 -p strehl-cli --lib --bins --tests --no-run || exit 1
bash mine.sh bash q.sh card tests3-lib.log cargo test --locked --jobs 4 --no-fail-fast -p strehl-cli --lib --bins
bash mine.sh bash q.sh card tests3-int.log cargo test --locked --jobs 4 --no-fail-fast -p strehl-cli --test '*' -- --test-threads 2
grep "test result\|FAILED\|^exit" tests3-*.log
