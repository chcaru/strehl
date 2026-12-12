#!/bin/sh
cd /c/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts || exit 2
S=/c/strehl-scratch/impl/frame-blur
C=C:/strehl-scratch/impl/wt/frame-blur/target/release/strehl-raw-archive.exe
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 60; done
FB_HALF=1 python -X faulthandler fb_measure.py $C $S/rows-r2a.jsonl.gz @C:/strehl-scratch/impl/frame-blur/spec-r2a.txt > $S/r2a.log 2>&1
echo "r2a exit $?" >> $S/r2a.log
FB_HALF=1 FB_MAX_ORD=16 python -X faulthandler fb_measure.py $C $S/rows-r2b.jsonl.gz @C:/strehl-scratch/impl/frame-blur/spec-r2b.txt > $S/r2b.log 2>&1
echo "r2b exit $?" >> $S/r2b.log
