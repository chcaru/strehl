# both programs of one commit, detached: bash pair.sh <commit>
. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $W; git checkout --detach $1 || exit 1; [ -z "$(git status --porcelain)" ] || { git status --short | head; exit 1; }
touch crates/strehl-cli/build.rs; find crates -name '*.rs' -newermt '1 hour ago' | wc -l
cargo build --locked --release --jobs 4 -p strehl-cli --bin strehl || exit 1
cargo build --locked --release --jobs 4 -p strehl-edit --bin strehl-history || exit 1
for p in strehl strehl-history; do h=$(sha256sum $S/target/release/$p.exe | cut -c1-12); n=$p; [ $1 = e5c4661d1 ] && n=$p-main; cp $S/target/release/$p.exe $S/bin/$n-$1-$h.exe; echo "PAIR $n-$1-$h.exe names: $(grep -aoE "(e5c4661d1|dd47e97d3)[0-9a-f]*" $S/target/release/$p.exe | sort | uniq -c | tr '\n' ' ')"; done
