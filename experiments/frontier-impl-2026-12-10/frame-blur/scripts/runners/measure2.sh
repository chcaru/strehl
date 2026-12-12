#!/bin/sh
cd /c/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts || exit 2
S=/c/strehl-scratch/impl/frame-blur
C=C:/strehl-scratch/impl/frame-blur/bin/strehl-raw-archive.exe
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do echo "quiet.flag; waiting" >> $S/measure2.log; sleep 60; done
FB_HALF=1 python -X faulthandler fb_measure.py $C $S/rows-b2.jsonl.gz @C:/strehl-scratch/impl/frame-blur/spec-b2.txt >> $S/measure2.log 2>&1
echo "batch b2 exit $?" >> $S/measure2.log
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do echo "quiet.flag; waiting" >> $S/measure2.log; sleep 60; done
python -X faulthandler fb_measure.py $C $S/rows-b1.jsonl.gz @C:/strehl-scratch/impl/frame-blur/spec-b1.txt >> $S/measure2.log 2>&1
echo "batch b1 exit $?" >> $S/measure2.log
echo done >> $S/measure2.log
