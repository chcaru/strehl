#!/bin/bash
# Lane qh-atlas: the butterfly with highlight fusion off, to test whether the stall after the fold belongs to
# the highlight companions of demoted groups (a path the stacks that finished never took).
cd /c/strehl-scratch/impl/qh-atlas
until grep -q batch8-done batch8.out; do sleep 30; done
python -I scripts/render2.py bfly6-hlf-off D:/StrehlCaptures/stack-1796648455445-2293 STREHL_HIGHLIGHT_FUSION=off
echo batch9-done
