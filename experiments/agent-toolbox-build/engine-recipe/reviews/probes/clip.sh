. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $W
A=$1
git checkout -q $A -- crates || exit 1
for c in cli core; do cargo clippy --locked --jobs 4 --keep-going -p strehl-$c --all-targets --no-deps -- -D warnings > $S/clippy-$c-$2.log 2>&1; echo "$2 $c clippy exit $?"; done
cargo test --locked --jobs 4 -p strehl-cli --doc > $S/doc-$2.log 2>&1; echo "$2 doc test exit $?"
cargo fmt -p strehl-cli -- --check > $S/fmt-$2.log 2>&1; echo "$2 fmt exit $?"
