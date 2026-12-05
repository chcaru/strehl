#!/bin/sh
# Off-path identity: HEAD (f4d89cf15) against the working tree, every new switch unset, scarab stack,
# each arm with its own fresh cache seeded only with the ordinary sidecar (so its key is exercised too).
set -u
S=/c/strehl-scratch
G=$S/ga-impl
REPO=/c/dev/blog/death-of-software/projects/strehl
(cd $S/wt-head && CARGO_TARGET_DIR=C:/strehl-scratch/wt-head-target cargo build --release --locked -p strehl-cli > $G/id-build-head.log 2>&1; echo "head build exit $?")
(cd $REPO && cargo build --release --locked -p strehl-cli > $G/id-build-cur.log 2>&1; echo "cur build exit $?")
grep -c "Compiling strehl-cli" $G/id-build-head.log $G/id-build-cur.log
cp $S/wt-head-target/release/strehl.exe $G/strehl-head.exe
cp $REPO/target/release/strehl.exe $G/strehl-cli.exe
for arm in head cur; do
  rm -rf $G/cache-$arm; mkdir -p $G/cache-$arm
  cp $G/cache/stack-1796268703331-23913-8a5aaeddca36db32.warpmap.txt $G/cache-$arm/
  exe=$G/strehl-cli.exe; [ $arm = head ] && exe=$G/strehl-head.exe
  mkdir -p $G/out/id-$arm
  env -u STREHL_ALIGN_TILES STREHL_PIXEL_SHIFT=remosaic STREHL_CACHE_DIR='C:\strehl-scratch\ga-impl\cache-'$arm \
    RAYON_NUM_THREADS=32 STREHL_PYRAMID_WORKERS=32 \
    $exe stack 'D:\StrehlCaptures\stack-1796268703331-23913' --merge pyramid --srgb \
    --out 'C:\strehl-scratch\ga-impl\out\id-'$arm'\result.tiff' --linear-master 'C:\strehl-scratch\ga-impl\out\id-'$arm'\master.tiff' \
    > $G/out/id-$arm/log.txt 2>&1
  echo "$arm render exit $?"
  ls $G/cache-$arm
done
python $G/idcmp.py
