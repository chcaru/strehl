#!/bin/sh
# Lane d6-gainmap, round 3: the gain-map file under four map designs, on the three pictures, through the
# product's export (example gainmap-web, export_image_with_gain_map_design). The first run per picture is the
# full mode (today's HDR file, the SDR file, the default design's gain-map file, and the renditions); each
# other design writes only its gain-map file into web/<design>-<tag>/, beside copies of the shared files.
#   d0: offset 0, ground -24 stops, gamma 4 (the build the review checked)
#   d1: offset 1/64, ground -6, gamma 1 (the new default)
#   d2: offset 1/256, ground -6, gamma 1
#   d3: offset 1/1024, ground -6, gamma 1
S=/c/strehl-scratch/impl/d6-gainmap
EX=$S/bin/gainmap-web.exe
LOG=$S/results/designs-identity.txt
sha256sum $EX > $LOG
for pair in harl:strehl-1795373067952-16708-0 moth:strehl-1796662060204-26336-0 scarab:strehl-1796501579584-8236-0; do
  tag=${pair%%:*}; dir=${pair#*:}
  SRC=/c/Users/chris/Pictures/Strehl/$dir
  B=$S/web/d1-$tag
  rm -rf $B; mkdir -p $B
  cp $SRC/result.strehl-edits.json $B/recipe.json
  sha256sum $SRC/master.tiff $B/recipe.json >> $LOG
  $EX $SRC/master.tiff $B/recipe.json $B 0 > $B/run.log 2>&1
  echo "d1 $tag exit $?" >> $LOG
  for d in "d0 0 -24 4" "d2 0.00390625 -6 1" "d3 0.0009765625 -6 1"; do
    set -- $d
    D=$S/web/$1-$tag
    rm -rf $D; mkdir -p $D
    cp $B/recipe.json $B/web-hdr.avif $B/web-sdr.avif $B/sdr.f32 $B/hdr.f32 $D/
    $EX $SRC/master.tiff $D/recipe.json $D 0 gm-only $2 $3 $4 > $D/run.log 2>&1
    echo "$1 $tag exit $?" >> $LOG
    # keep the full run's report for the renditions' size, with this design's export report
    python -c "import json,sys; a=json.load(open(sys.argv[1])); b=json.load(open(sys.argv[2])); a['web-gm.avif']=b['web-gm.avif']; a['design']=b.get('design'); json.dump(a,open(sys.argv[2],'w'),indent=1)" $B/report.json $D/report.json
  done
done
sha256sum $S/web/*/web-gm.avif $S/web/d1-*/web-hdr.avif $S/web/d1-*/web-sdr.avif >> $LOG
