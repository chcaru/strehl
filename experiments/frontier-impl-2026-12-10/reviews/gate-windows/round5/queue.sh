#!/bin/sh
E=C:/strehl-scratch/impl/wt/gate-windows/target/release/strehl.exe
cd C:/strehl-scratch/impl/review-gate5
r() { tag=$1; shift; cap=$1; shift; python render.py "$tag" "$E" "$cap" "$@"; }
SC=D:/StrehlCaptures/stack-1796268703331-23913
BF=D:/StrehlCaptures/stack-1796648455445-2293
r sc-A $SC STREHL_RESTORE_PLAN_LOG=1
r sc-C $SC STREHL_PIXEL_SHIFT_OFFSETS=windows-first STREHL_RESTORE_PLAN_LOG=1
echo sc-done
r bf-A $BF STREHL_RESTORE_PLAN_LOG=1
r bf-C $BF STREHL_PIXEL_SHIFT_OFFSETS=windows-first STREHL_RESTORE_PLAN_LOG=1
echo queue-done
