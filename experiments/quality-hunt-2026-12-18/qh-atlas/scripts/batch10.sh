#!/bin/bash
# Lane qh-atlas: the night11 close-up stalled after its last frame like the butterfly. Two arms on it (64
# planes, cheaper than the butterfly): highlight fusion off; more decode threads and read-ahead.
cd /c/strehl-scratch/impl/qh-atlas
S=/c/strehl-scratch/impl/rig/caps/night11/product/stack-1797591159745-115392
until grep -q batch4-done batch4.out; do sleep 30; done
python -I scripts/render2.py n11-hlf-off $S STREHL_HIGHLIGHT_FUSION=off
python -I scripts/render2.py n11-decode8 $S STREHL_DECODE_THREADS=8 STREHL_READ_AHEAD_MB=2048
echo batch10-done
