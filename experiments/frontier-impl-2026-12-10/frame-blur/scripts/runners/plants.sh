#!/bin/sh
cd /c/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts || exit 2
S=/c/strehl-scratch/impl/frame-blur
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 60; done
python -X faulthandler fb_measure.py --plant C:/strehl-scratch/impl/frame-blur/bin/strehl-raw-archive.exe $S/plants.jsonl.gz C:/strehl-scratch/impl/frame-blur/plants.json > $S/plants.log 2>&1
echo "plants exit $?" >> $S/plants.log
