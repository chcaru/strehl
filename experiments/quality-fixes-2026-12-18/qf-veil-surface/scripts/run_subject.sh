#!/usr/bin/env bash
# Lane qf-veil-surface, round 2: one subject through dump -> the review's wsurf.py (unchanged) -> criterion.py ->
# the review's audit.py and voids.py (unchanged) -> outside.py; on the close-up also rect_composite.py, the review's
# deep_profile.py and the hair windows. Deletes the subject's dump and renders at the end (numbers are in results/).
#   bash run_subject.sh <label> <capture> <whole-frame region index> <rects> <variant> [extra render env ...]
set -u
LAB=$1; CAP=$2; REG=$3; RECTS=$4; VAR=$5; shift 5
X=/c/strehl-scratch/impl/wt/qf-review-veil/experiments/quality-fixes-2026-12-18
S=$X/qf-veil-surface/scripts
RV=$X/reviews/qf-veil-surface/scripts
P=C:/strehl-scratch/impl/qf-veil-surface
OUT=$X/qf-veil-surface/results/round2
mkdir -p $OUT /c/strehl-scratch/impl/qf-veil-surface/dump/$LAB
cd /c/strehl-scratch/impl/wt/qf-review-veil
if [ ! -f $P/$LAB-wsurf.npz ]; then
  python -I $S/render.py $LAB-dump C:/strehl-scratch/impl/qf-veil-surface/bin/strehl.exe $CAP "$@" \
    "STREHL_DEPTH_STEP_DUMP=$P/dump/$LAB/d" "STREHL_DEPTH_STEP_DUMP_RECT=$RECTS" STREHL_DEPTH_STEP_DUMP_NAMES=l,w,ev
  rc=$?; echo "render exit $rc"; [ $rc -eq 0 ] || exit $rc
  python -I $RV/wsurf.py $P/dump/$LAB/d $REG $P/$LAB-wsurf.npz > $OUT/$LAB-wsurf.txt 2>&1; echo "wsurf exit $?"
fi
python -I $S/criterion.py $P/dump/$LAB/d $REG $P/$LAB-wsurf.npz $P/$LAB-v$VAR.npz VARIANT=$VAR > $OUT/$LAB-v$VAR-criterion.txt 2>&1
echo "criterion exit $?"
M=$P/render/$LAB-dump/master.tiff
python -I $RV/audit.py $P/$LAB-v$VAR.npz $M $P/audit-$LAB-v$VAR $LAB-v$VAR ncrops=12 > $OUT/$LAB-v$VAR-audit.txt 2>&1; echo "audit exit $?"
cp $P/audit-$LAB-v$VAR/$LAB-v$VAR-regions.tsv $P/audit-$LAB-v$VAR/$LAB-v$VAR-summary.txt $OUT/
python -I $RV/voids.py $LAB-v$VAR $P/$LAB-v$VAR.npz > $OUT/$LAB-v$VAR-voids.txt 2>&1; echo "voids exit $?"
if [ "$LAB" = "cu" ]; then
  python -I $S/outside.py $OUT/$LAB-v$VAR-regions.tsv $P/$LAB-v$VAR.npz 0,0,900,4690 > $OUT/$LAB-v$VAR-outside.txt 2>&1
  python -I $S/rect_composite.py $P/dump/$LAB/d 0 $P/$LAB-v$VAR.npz $P/$LAB-v$VAR-rect0.npz > $OUT/$LAB-v$VAR-rect0.txt 2>&1
  python -I $RV/deep_profile.py $P/dump/$LAB/d 0 $P/$LAB-v$VAR-rect0.npz $OUT/$LAB-v$VAR-deep-profile.json > $OUT/$LAB-v$VAR-deep-profile.txt 2>&1; echo "deep exit $?"
  python -I $S/measure_arm.py $P/$LAB-v$VAR-rect0.npz $RV/hairs-closeup-review.json $OUT/$LAB-v$VAR-hairs-review.json 2 > /dev/null 2>&1; echo "hairs exit $?"
  python -I $S/measure_arm.py $P/$LAB-v$VAR-rect0.npz $S/controls-closeup.json $OUT/$LAB-v$VAR-controls-r0.json 2 > /dev/null 2>&1
  python -I $S/rect_composite.py $P/dump/$LAB/d 1 $P/$LAB-v$VAR.npz $P/$LAB-v$VAR-rect1.npz > /dev/null 2>&1
  python -I $S/measure_arm.py $P/$LAB-v$VAR-rect1.npz $S/controls-closeup.json $OUT/$LAB-v$VAR-controls-r1.json 2 > /dev/null 2>&1
else
  python -I $S/outside.py $OUT/$LAB-v$VAR-regions.tsv $P/$LAB-v$VAR.npz > $OUT/$LAB-v$VAR-outside.txt 2>&1
fi
echo done
