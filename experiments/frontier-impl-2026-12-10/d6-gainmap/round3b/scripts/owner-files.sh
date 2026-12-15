#!/bin/sh
# Lane d6-gainmap: the owner's check page, refreshed with head 4782da4f7's gain-map files at the export's default
# design (offsets 1/64, ground 6 stops down, gamma 1). The example gainmap-web runs the owner's Web preset three
# ways; today's file and the SDR export are compared with the page's by hash, the gain-map file replaces the page's.
S=/c/strehl-scratch/impl/d6-gainmap
EX=$S/bin/gainmap-web.exe
LOG=$S/results/owner-files.txt
sha256sum $EX > $LOG
for pair in harl:strehl-1795373067952-16708-0 moth:strehl-1796662060204-26336-0 scarab:strehl-1796501579584-8236-0; do
  tag=${pair%%:*}; dir=${pair#*:}
  SRC=/c/Users/chris/Pictures/Strehl/$dir
  D=$S/web/$tag
  rm -rf $D; mkdir -p $D
  cp $SRC/result.strehl-edits.json $D/recipe.json
  sha256sum $SRC/master.tiff $D/recipe.json >> $LOG
  $EX $SRC/master.tiff $D/recipe.json $D 0 > $D/run.log 2>&1
  echo "$tag exit $?" >> $LOG
  sha256sum $D/web-hdr.avif $D/web-sdr.avif $D/web-gm.avif $S/for-owner/$tag/today-hdr-web.avif $S/for-owner/$tag/sdr-export.avif $S/for-owner/$tag/gain-map.avif >> $LOG
done
