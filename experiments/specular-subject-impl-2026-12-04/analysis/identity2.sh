#!/bin/sh
# Off-path identity again with the final binary (no rebuild): HEAD binary vs working tree, every new switch unset.
set -u
G=/c/strehl-scratch/ga-impl
sha256sum $G/strehl-cli.exe $G/strehl-head.exe
for arm in head cur; do
  rm -rf $G/cache-$arm; mkdir -p $G/cache-$arm
  cp $G/cache/stack-1796268703331-23913-8a5aaeddca36db32.warpmap.txt $G/cache-$arm/
  exe=$G/strehl-cli.exe; [ $arm = head ] && exe=$G/strehl-head.exe
  rm -rf $G/out/id-$arm; mkdir -p $G/out/id-$arm
  env STREHL_PIXEL_SHIFT=remosaic STREHL_CACHE_DIR='C:\strehl-scratch\ga-impl\cache-'$arm \
    RAYON_NUM_THREADS=32 STREHL_PYRAMID_WORKERS=32 \
    $exe stack 'D:\StrehlCaptures\stack-1796268703331-23913' --merge pyramid --srgb \
    --out 'C:\strehl-scratch\ga-impl\out\id-'$arm'\result.tiff' --linear-master 'C:\strehl-scratch\ga-impl\out\id-'$arm'\master.tiff' \
    > $G/out/id-$arm/log.txt 2>&1
  echo "$arm render exit $?"
  ls $G/cache-$arm
done
env | grep -c '^STREHL_' || true
python $G/idcmp.py
rm -f $G/out/id-*/*.tiff
rm -rf $G/cache-head $G/cache-cur
