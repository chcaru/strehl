#!/bin/bash
# Lane qh-atlas second pass: after the N11-off arm, if the butterfly still has no master, one render with the
# desktop's own resource settings (32 workers, decode threads and read-ahead at the engine's defaults), to tell a
# hang of the night's lean settings from one the owner's desktop would meet.
cd /c/strehl-scratch/impl/qh-atlas
until grep -q batch6-done batch6.out; do sleep 30; done
if [ ! -f r/bfly4-gated/master.tiff ]; then
  python -I scripts/render2.py bfly5-desktop D:/StrehlCaptures/stack-1796648455445-2293 \
    STREHL_DECODE_THREADS=- STREHL_READ_AHEAD_MB=- STREHL_PYRAMID_WORKERS=32 RAYON_NUM_THREADS=32
fi
echo batch7-done
