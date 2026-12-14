#!/bin/sh
# build-example.sh <base|head>
# Build the lane's d5-export example against the base's strehl-edit sources
# (base) or the lane's head sources (head), in the lane's target dir, and copy
# the binary to the review scratch.
W=/c/strehl-scratch/impl/wt/review-finish
S=/c/strehl-scratch/impl/review-finish
cd "$W" || exit 9
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet.flag present; not building"; exit 8; fi
export NASM="C:/Users/chris/AppData/Local/bin/NASM/nasm.exe"
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\finish-export\target'
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
L="$S/build-$1.log"
case "$1" in
  base) git checkout e460c0ab6 -- crates/strehl-edit/src || exit 7 ;;
  head) git checkout HEAD -- crates/strehl-edit/src || exit 7 ;;
  *) echo "base or head"; exit 6 ;;
esac
# Fresh mtimes so cargo cannot reuse the other arm's build.
find crates/strehl-edit/src -name '*.rs' -exec touch {} +
git status --short > "$L"
git diff --stat HEAD -- crates >> "$L"
cargo build --release --locked -p strehl-edit --example d5-export >> "$L" 2>&1
rc=$?
echo "rc=$rc" >> "$L"
if [ $rc -eq 0 ]; then
  mkdir -p "$S/bin-$1"
  cp /c/strehl-scratch/impl/wt/finish-export/target/release/examples/d5-export.exe "$S/bin-$1/"
  sha256sum "$S/bin-$1/d5-export.exe" >> "$L"
fi
# Always leave the tree at the lane's head.
git checkout HEAD -- crates/strehl-edit/src
git status --short >> "$L"
exit $rc
