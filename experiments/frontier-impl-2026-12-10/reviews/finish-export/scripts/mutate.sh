#!/bin/sh
# mutate.sh <name> : apply one mutation with sed, run the lane's linear-first tests, restore.
cd /c/strehl-scratch/impl/wt/review-finish || exit 9
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet.flag present"; exit 8; fi
export NASM="C:/Users/chris/AppData/Local/bin/NASM/nasm.exe"
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\finish-export\target'
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
L=/c/strehl-scratch/impl/review-finish/mutate-$1.log
case $1 in
  nohold) sed -i 's/        hold_local_range(&mut buffer.pixels, &reference, buffer.size, cancel)?;/        let _ = (\&reference, hold_local_range as fn(\&mut [f32], \&[f32], [u32; 2], \&AtomicBool) -> Result<()>);/' crates/strehl-edit/src/export-pipeline.rs ;;
  mitchell) sed -i 's/    resize_rgb_with(pixels, from, to, Kernel::Tent, false, cancel)/    resize_rgb_with(pixels, from, to, Kernel::Filter(ResizeFilter::Mitchell), false, cancel)/' crates/strehl-edit/src/resample.rs ;;
esac
git diff --stat > $L
git diff >> $L
cargo test --locked -p strehl-edit --lib linear_first_tests >> $L 2>&1; echo "TEST rc=$?" >> $L
git checkout -- crates/strehl-edit/src
git status --short >> $L
