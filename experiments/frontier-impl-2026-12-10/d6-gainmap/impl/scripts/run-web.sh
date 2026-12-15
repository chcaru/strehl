#!/bin/sh
# Lane d6-gainmap: the owner's Web preset three ways (today's HDR AVIF, the plain SDR AVIF, the gain-map AVIF)
# on the three pictures, with this branch's example (crates/strehl-edit/examples/gainmap-web.rs), copied to
# scratch with its hash recorded. Masters and recipes read only; recipes copied first.
S=/c/strehl-scratch/impl/d6-gainmap
EX=$S/bin/gainmap-web.exe
sha256sum $EX > $S/results/web-identity.txt
for pair in harl:strehl-1795373067952-16708-0 moth:strehl-1796662060204-26336-0 scarab:strehl-1796501579584-8236-0; do
  tag=${pair%%:*}; dir=${pair#*:}
  SRC=/c/Users/chris/Pictures/Strehl/$dir
  rm -rf $S/web/$tag; mkdir -p $S/web/$tag
  cp $SRC/result.strehl-edits.json $S/web/$tag/recipe.json
  sha256sum $SRC/master.tiff $S/web/$tag/recipe.json >> $S/results/web-identity.txt
  $EX $SRC/master.tiff $S/web/$tag/recipe.json $S/web/$tag 0 > $S/web/$tag/run.log 2>&1
  echo "$tag exit $?" | tee -a $S/results/web-identity.txt
  sha256sum $S/web/$tag/*.avif >> $S/results/web-identity.txt
done
