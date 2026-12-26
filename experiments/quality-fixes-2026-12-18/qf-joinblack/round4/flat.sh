# Runs flat-light.rs as an example of strehl-core and takes it out again. The builders' lock must be held by the caller.
E=crates/strehl-core/examples/flat-light.rs
cp experiments/quality-fixes-2026-12-18/qf-joinblack/round4/flat-light.rs $E
cargo run --locked --release --jobs 4 -p strehl-core --example flat-light; r=$?
rm $E
exit $r
