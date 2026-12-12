#!/bin/sh
E=C:/strehl-scratch/impl/wt/gate-windows/target/release/strehl.exe
R=C:/strehl-scratch/impl/rig/caps
cd C:/strehl-scratch/impl/review-gate
until grep -q queue2-done queue2.log 2>/dev/null; do sleep 20; done
python render.py B5-B-ship "$E" $R/stack-1796952361956-8919 STREHL_PIXEL_SHIFT_OFFSETS=windows-first
python render.py B6-B-ship "$E" $R/stack-1796952647213-8919 STREHL_PIXEL_SHIFT_OFFSETS=windows-first
echo queue3-done
