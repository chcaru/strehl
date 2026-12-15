#!/bin/sh
# Review of lane restore-short: the owner's four recent stacks at full span, thinned to every second plane (step 12
# to 16: 0.66 to 0.76 of each stack's measured finest width, the nearest the captures allow to the planner's 0.6),
# no highlight groups (the plan's tiles and member-1's near-clip verdicts do not read them; fewer usable tiles is the
# conservative side). One arm at a time, COPIED from the capture into scratch (make_arm.py, the step-thin review's),
# rendered with the lane's build, switches unset (candidate 10's behaviour), a fresh copy of the owner's store, the
# plan log on, then deleted. The striped scarab's whole stack is rendered in place for its counts at the owner's step.
set -u
S=/c/strehl-scratch/impl/wt/review-short/experiments/frontier-impl-2026-12-10/reviews/restore-short
EXE=C:/strehl-scratch/impl/review-short/bin/strehl.exe
A=C:/strehl-scratch/impl/review-short/arms
ST=STORE_IN=C:/strehl-scratch/impl/review-short/store/optical-cutoffs.json
CH=CHOICES_IN=C:/strehl-scratch/impl/review-short/store/optical-restore-choices.json
PL=STREHL_RESTORE_PLAN_LOG=1
mkdir -p "$A"
one() {
  tag=$1; cap=$2; n=$3; k=$4; ph=$5
  python -I "$S/make_arm.py" "$cap" - 1 "$n" "$k" "$ph" none 25 2 || { echo "$tag: not enough disk"; return; }
  python -I "$S/make_arm.py" "$cap" "$A/$tag" 1 "$n" "$k" "$ph" none
  python -I "$S/render.py" "$tag" "$EXE" "$A/$tag" $ST $CH $PL
  rm -rf "$A/$tag"
}
# Off and on identity on the product stack (candidate 10's default master dbbd6f27).
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
python -I "$S/render.py" prod-unset "$EXE" "$PROD"
python -I "$S/render.py" prod-both "$EXE" "$PROD" STREHL_RESTORE_SAY_WHY=on STREHL_RESTORE_SHORT_STAND_IN=on
# The weevil's 11-plane window (planes 116 to 137, every second): the stand-in on the owner's store (expect the
# lane's 5bce05fb), and on a store with one planted, unscreened, wrong f/5.6 record (green 0.55) near its focus.
W=D:/StrehlCaptures/stack-1795460665629-8651
python -I "$S/make_arm.py" "$W" "$A/wK2w" 116 137 2 0 none
python -I "$S/plant.py" C:/strehl-scratch/impl/review-short/store/optical-cutoffs.json C:/strehl-scratch/impl/review-short/store-planted.json 0.55
python -I "$S/render.py" wK2w-on "$EXE" "$A/wK2w" $ST $CH STREHL_RESTORE_SHORT_STAND_IN=on STREHL_RESTORE_SAY_WHY=on STREHL_RESTORE_CUTOFF_CHECK=on KEEP_MASTER=1
python -I "$S/render.py" wK2w-planted "$EXE" "$A/wK2w" STORE_IN=C:/strehl-scratch/impl/review-short/store-planted.json $CH STREHL_RESTORE_SHORT_STAND_IN=on STREHL_RESTORE_CUTOFF_CHECK=on KEEP_MASTER=1
python -I "$S/render.py" wK2w-say "$EXE" "$A/wK2w" $ST $CH STREHL_RESTORE_SAY_WHY=on
python -I "$S/render.py" wK2w-off "$EXE" "$A/wK2w" $ST $CH STREHL_OPTICAL_RESTORE=off KEEP_MASTER=1
rm -rf "$A/wK2w"
python -I "$S/render.py" sW "$EXE" D:/StrehlCaptures/stack-1796516720085-650 $ST $CH $PL
one bK2 D:/StrehlCaptures/stack-1796648455445-2293 99 2 0
one sK2 D:/StrehlCaptures/stack-1796516720085-650 135 2 0
one gK2 D:/StrehlCaptures/stack-1796268703331-23913 182 2 0
one wK2 D:/StrehlCaptures/stack-1795460665629-8651 199 2 0
echo arms done
