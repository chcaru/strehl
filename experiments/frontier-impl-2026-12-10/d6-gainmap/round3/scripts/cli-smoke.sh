#!/bin/sh
# Lane d6-gainmap: the command line's gate. `develop --gain-map` without STREHL_GAIN_MAP is refused; with it, the
# file is a gain-map AVIF libavif reads. The harlequin (read only), full size, quality 90, speed 10.
S=/c/strehl-scratch/impl/d6-gainmap
CLI=$S/bin/strehl-cli-new.exe
SRC=/c/Users/chris/Pictures/Strehl/strehl-1795373067952-16708-0
OUT=$S/smoke
rm -rf $OUT; mkdir -p $OUT
cp $SRC/result.strehl-edits.json $OUT/recipe.json
{
  sha256sum $CLI
  env -u STREHL_GAIN_MAP $CLI develop --recipe $OUT/recipe.json --out $OUT/refused.avif --gain-map --quality 90 --speed 10 $SRC/master.tiff 2>&1 | tail -2
  echo "without switch: exit ${PIPESTATUS:-see above}"
} > $S/results/cli-smoke.txt 2>&1
env -u STREHL_GAIN_MAP $CLI develop --recipe $OUT/recipe.json --out $OUT/refused.avif --gain-map --quality 90 --speed 10 $SRC/master.tiff > /dev/null 2>&1
echo "without switch: exit $? ; file exists: $(test -e $OUT/refused.avif && echo yes || echo no)" >> $S/results/cli-smoke.txt
STREHL_GAIN_MAP=on $CLI develop --recipe $OUT/recipe.json --out $OUT/gm.avif --gain-map --quality 90 --speed 10 $SRC/master.tiff > $OUT/gm.json 2>&1
echo "with switch: exit $?" >> $S/results/cli-smoke.txt
grep -E '"bytes"|"map_bytes"|"alternate_headroom"|"transfer"' $OUT/gm.json >> $S/results/cli-smoke.txt
$S/tools/libavif-1.4.2/avifgainmaputil.exe printmetadata $OUT/gm.avif >> $S/results/cli-smoke.txt 2>&1
echo "printmetadata exit $?" >> $S/results/cli-smoke.txt
cat $S/results/cli-smoke.txt
rm -rf $OUT
