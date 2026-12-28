. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $W
cargo build --locked --release --jobs 4 -p strehl-cli --bin strehl || exit 1
cp $S/target/release/strehl.exe $S/bin/strehl-c8fe5f8d3.exe; sha256sum $S/bin/*.exe
