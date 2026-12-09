#!/bin/sh
# Review lane, batch 2: E1 arms with the restoration off, for what the restoration adds per tile.
R=C:/strehl-wt/review/experiments/fixes2-2026-12-09/review/render.py
E1=D:/StrehlCaptures/stack-1796817766087-6379
A=C:/strehl-scratch/sw/fix2-review/caps/stack-1796817766087-6379
python -I $R e1b-off "$E1" --master STREHL_OPTICAL_RESTORE=off
python -I $R e1a-off "$A" --master STREHL_OPTICAL_RESTORE=off
echo batch2 done
