#!/bin/sh
cd /c/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts || exit 2
S=/c/strehl-scratch/impl/frame-blur
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 60; done
FB_HALF=1 python -X faulthandler fb_measure.py C:/strehl-scratch/impl/wt/frame-blur/target/release/strehl-raw-archive.exe $S/rows-r4lib.jsonl.gz @C:/strehl-scratch/impl/frame-blur/spec-r4lib.txt > $S/r4lib.log 2>&1
echo "r4lib exit $?" >> $S/r4lib.log
