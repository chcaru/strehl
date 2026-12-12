#!/bin/sh
cd /c/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts || exit 2
S=/c/strehl-scratch/impl/frame-blur
C=C:/strehl-scratch/impl/wt/frame-blur/target/release/strehl-raw-archive.exe
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 60; done
FB_HALF=1 python -X faulthandler fb_measure.py $C $S/rows-r3a.jsonl.gz @C:/strehl-scratch/impl/frame-blur/spec-r3a.txt > $S/r3a.log 2>&1
echo "r3a exit $?" >> $S/r3a.log
FB_HALF=1 python -X faulthandler fb_measure.py $C $S/rows-r3lib.jsonl.gz @C:/strehl-scratch/impl/frame-blur/spec-r3lib.txt > $S/r3lib.log 2>&1
echo "r3lib exit $?" >> $S/r3lib.log
