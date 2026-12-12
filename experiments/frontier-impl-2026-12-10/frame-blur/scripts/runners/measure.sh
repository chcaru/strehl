#!/bin/sh
# lane frame-blur: the per-frame measures, two batches, logs kept
cd /c/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts || exit 2
S=/c/strehl-scratch/impl/frame-blur
C=C:/strehl-scratch/impl/frame-blur/bin/strehl-raw-archive.exe
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do echo "quiet.flag; waiting" >> $S/measure.log; sleep 60; done
python -X faulthandler fb_measure.py $C $S/rows-a.jsonl.gz @C:/strehl-scratch/impl/frame-blur/spec-a.txt >> $S/measure.log 2>&1
echo "batch a exit $?" >> $S/measure.log
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do echo "quiet.flag; waiting" >> $S/measure.log; sleep 60; done
python -X faulthandler fb_measure.py $C $S/rows-b.jsonl.gz @C:/strehl-scratch/impl/frame-blur/spec-b.txt >> $S/measure.log 2>&1
echo "batch b exit $?" >> $S/measure.log
echo "done" >> $S/measure.log
