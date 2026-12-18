#!/bin/bash
# Lane qh-atlas second pass: if the butterfly stalled with both worker settings, one arm with N11's rebuild of
# refused four-shot groups switched off (STREHL_PIXEL_SHIFT_ASSEMBLY=gated), the stage its log shows active on
# 41 demoted groups and on none of the stacks that finished.
cd /c/strehl-scratch/impl/qh-atlas
until grep -q batch3-done batch3.out; do sleep 30; done
if [ ! -f r/bfly2/master.tiff ] && [ ! -f r/bfly3/master.tiff ]; then
  python -I scripts/render2.py bfly4-gated D:/StrehlCaptures/stack-1796648455445-2293 STREHL_PIXEL_SHIFT_ASSEMBLY=gated
fi
echo batch6-done
