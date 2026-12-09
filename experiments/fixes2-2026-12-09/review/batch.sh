#!/bin/sh
# Review lane renders (fix2-review-2026-12-09): origin/main 15eefc96d, one render per render.lock hold.
R=C:/strehl-wt/review/experiments/fixes2-2026-12-09/review/render.py
E1=D:/StrehlCaptures/stack-1796817766087-6379
M1=D:/StrehlCaptures/stack-1796815577662-6379
BF=D:/StrehlCaptures/stack-1796648455445-2293
A=C:/strehl-scratch/sw/fix2-review/caps/stack-1796817766087-6379
[ -d "$A" ] || python -I C:/strehl-wt/review/experiments/fixes2-2026-12-09/highlights/make_arm_a.py "$E1" C:/strehl-scratch/sw/fix2-review/caps
python -I $R e1b-main "$E1" --master
python -I $R e1a-main "$A" --master
python -I $R m1-main "$M1" --master
python -I $R bfly-main "$BF" --master
echo batch done
