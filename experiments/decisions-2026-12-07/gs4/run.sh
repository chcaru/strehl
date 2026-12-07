#!/usr/bin/env bash
# The gs4 lane's commands, in the order run (2026-12-07). Captures read only; everything written
# under C:/strehl-scratch/day/gs4 (deleted at the end; results copied to results/).
# CLI: release build of origin/main cfd53382c in C:/strehl-wt/gs4 (render.py's default).
set -euo pipefail
E=C:/strehl-scratch/day/gs4
HERE=$(cd "$(dirname "$0")" && pwd)
AN=$HERE/../../improvement-opportunities-2026-12-05/analysis
S1=D:/StrehlCaptures/stack-1796268703331-23913   # green scarab, f/5.6, 2.5 s + 1/30 s
S2=D:/StrehlCaptures/stack-1796590004308-2293    # butterfly, f/5.6, 0.5 s + 1/20 and 1/200 s
S3=D:/StrehlCaptures/stack-1796648455445-2293    # butterfly, f/8, 1 s + 1/10 and 1/100 s
W1=$E/cache/stack-1796268703331-23913/stack-1796268703331-23913-61270763f2a1c311.warpmap.txt
W2=$E/cache/stack-1796590004308-2293/stack-1796590004308-2293-b60b06da33de959c.warpmap.txt
W3=$E/cache/stack-1796648455445-2293/stack-1796648455445-2293-ba3ef572f28fe4b1.warpmap.txt
cd "$HERE"

# renders: main's defaults (GS3 on) and GS3 off; GS3's ring at 6 and 8 plane px (a reading)
python render.py s1-default $S1 STREHL_GLINT_LAYER_DUMP=$E/out/s1-mask --keep
python render.py s1-gs3off $S1 STREHL_GLINT_LAYER=off --keep
python render.py s1-r6 $S1 STREHL_GLINT_LAYER_RADIUS=6 --keep
python render.py s1-r8 $S1 STREHL_GLINT_LAYER_RADIUS=8 --keep
python render.py s2-default $S2 STREHL_GLINT_LAYER_DUMP=$E/out/s2-mask --keep
python render.py s2-gs3off $S2 STREHL_GLINT_LAYER=off --keep
python render.py s3-default $S3 --keep

# through-focus crop cubes (member 1, every tier), regions in results/s?-regions*.json
for s in S1 S2 S3; do python "$AN/stack-index.py" "${!s}" $E/$s/index.json; done
python crop-cube.py $S1 $E/S1/index.json $W1 $E/S1/crops $E/S1/regions.json 1 8
python crop-cube.py $S1 $E/S1/index.json $W1 $E/S1/crops $E/S1/regions-legs.json 1 8
python crop-cube.py $S2 $E/S2/index.json $W2 $E/S2/crops $E/S2/regions.json 1 8
python crop-cube.py $S3 $E/S3/index.json $W3 $E/S3/crops $E/S3/regions.json 1 8

# the gate (the plan's measure, the gap floor, planted controls) and GS4's own model
python veil-gate.py $E/S1/crops $W1 $E/S1/regions.json $E/S1/gate.json 0.63 --plant
python veil-gate.py $E/S2/crops $W2 $E/S2/regions.json $E/S2/gate.json 0.64 --highlight-shutter 65736 --plant
python veil-gate.py $E/S3/crops $W3 $E/S3/regions.json $E/S3/gate.json 0.45 --highlight-shutter 65636 --plant
python veil-model.py $E/S1/crops $W1 $E/S1/regions.json $E/S1/model.json 0.63
python veil-model.py $E/S2/crops $W2 $E/S2/regions.json $E/S2/model.json 0.64 --highlight-shutter 65736
python veil-model.py $E/S3/crops $W3 $E/S3/regions.json $E/S3/model.json 0.45 --highlight-shutter 65636

# the grey discs: what they are, and the render against the single frame
python disc-origin.py $E/S1/crops $W1 $E/S1/regions-origin.json $E/S1/disc-origin.json
python halo.py $E/S1/crops $W1 $E/S1/regions-halo.json $E/S1/halo.json $E/png scarab - \
  "GS3 on (default)=$E/out/s1-default/master.tiff" "GS3 off=$E/out/s1-gs3off/master.tiff"
python halo.py $E/S1/crops $W1 $E/S1/regions-halo.json $E/S1/halo-radius.json $E/png-radius scarab - \
  "GS3 r4 (default)=$E/out/s1-default/master.tiff" "GS3 r6=$E/out/s1-r6/master.tiff" \
  "GS3 r8=$E/out/s1-r8/master.tiff" --only pron-a,pron-b,elytra-a
python halo.py $E/S2/crops $W2 $E/S2/regions.json $E/S2/halo.json $E/png butterfly 65736 \
  "GS3 on (default)=$E/out/s2-default/master.tiff" "GS3 off=$E/out/s2-gs3off/master.tiff"
python through-focus-strip.py $E/S1/crops $W1 $E/S1/regions.json pron-a 85 85 40 $E/tf-pron-a.png 2 \
  -12,-6,-3,0,3,6,12 "GS3 on=$E/out/s1-default/master.tiff" "GS3 off=$E/out/s1-gs3off/master.tiff"

# the owner's view: the delivered sRGB result at 1:1
SH=C:/strehl-scratch/day/shared/gs4
python owner-view.py $SH/scarab-pronotum-x7350-y3050-200px-result.png 7350 3050 200 \
  "GS3 on (default)=$E/out/s1-default/result.tiff" "GS3 off=$E/out/s1-gs3off/result.tiff"
python owner-view.py $SH/scarab-pronotum-x7300-y2900-400px-result.png 7300 2900 400 \
  "GS3 on (default)=$E/out/s1-default/result.tiff" "GS3 off=$E/out/s1-gs3off/result.tiff"
python owner-view.py $SH/scarab-elytra-x4600-y2700-400px-result.png 4600 2700 400 \
  "GS3 on (default)=$E/out/s1-default/result.tiff" "GS3 off=$E/out/s1-gs3off/result.tiff"
python owner-view.py $SH/butterfly-wing-x5700-y2500-200px-result.png 5700 2500 200 \
  "GS3 on (default)=$E/out/s2-default/result.tiff" "GS3 off=$E/out/s2-gs3off/result.tiff"
