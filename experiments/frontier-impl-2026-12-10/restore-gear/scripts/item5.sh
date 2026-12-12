#!/bin/sh
# Lane restore-gear, round 2, item 5: windows-first, the eight-tile check bypassed (STREHL_RESTORE_MIN_TILES=1), the
# cutoff (STREHL_OPTICAL_RESTORE_CUTOFF, R/G/B from green by 600/535/465 nm) and the blend transfer
# (STREHL_RESTORE_BLEND_PIN, R/G/B constants) pinned to the gear's value made without the rendered stack
# (pins.py, results/round2/pins.json). D = the gear's pins; cl / ch = the cutoff 15 % low / high; bh / bd = the
# blend transfer halved / doubled. Anr = today with the restoration off (the halo baseline for today).
set -u
until grep -q "round2-probe done" /c/strehl-scratch/impl/restore-gear/logs/round2-probe.log; do sleep 30; done
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
EXE=/c/strehl-scratch/impl/restore-gear/bin/v1/strehl.exe
R=C:/strehl-scratch/impl/rig/caps
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
MT=STREHL_RESTORE_MIN_TILES=1
CU=STREHL_OPTICAL_RESTORE_CUTOFF
BP=STREHL_RESTORE_BLEND_PIN
py() { python "$S/render.py" "$@" KEEP_MASTER=1; }
arms() {
  s=$1; cap=$2; d=$3; bd=$4; cl=$5; ch=$6; bh=$7; bdd=$8; full=$9
  py r5-$s-D "$EXE" "$cap" $WF $MT $CU=$d $BP=$bd STREHL_RESTORE_PLAN_LOG=1
  if [ "$full" = 1 ]; then
    py r5-$s-cl "$EXE" "$cap" $WF $MT $CU=$cl $BP=$bd
    py r5-$s-ch "$EXE" "$cap" $WF $MT $CU=$ch $BP=$bd
    py r5-$s-bh "$EXE" "$cap" $WF $MT $CU=$d $BP=$bh
    py r5-$s-bd "$EXE" "$cap" $WF $MT $CU=$d $BP=$bdd
  fi
}
arms b5 $R/stack-1796952361956-8919 0.4185,0.4693,0.5400 1.0795,1.0763,1.0635 0.3557,0.3989,0.4590 0.4813,0.5397,0.6210 0.5397,0.5382,0.5317 2.1589,2.1526,2.1270 1
arms b6 $R/stack-1796952647213-8919 0.4251,0.4767,0.5485 1.0822,1.0742,1.0616 0.3613,0.4052,0.4662 0.4889,0.5482,0.6308 0.5411,0.5371,0.5308 2.1643,2.1483,2.1233 1
arms b7 $R/stack-1796952883206-8919 0.4255,0.4772,0.5490 1.0746,1.0778,1.0648 0.3616,0.4056,0.4666 0.4893,0.5487,0.6313 0.5373,0.5389,0.5324 2.1492,2.1556,2.1295 1
arms b2 $R/stack-1796947486220-8919 0.4253,0.4770,0.5488 1.0770,1.0776,1.0641 x x x x 0
py r5-b5-Anr "$EXE" $R/stack-1796952361956-8919 STREHL_OPTICAL_RESTORE=off
py r5-b6-Anr "$EXE" $R/stack-1796952647213-8919 STREHL_OPTICAL_RESTORE=off
# The 3.2 s stacks as shipped and under round 5 are needed as masters too (the probe batch dropped them).
python "$S/render.py" r5-b7-A "$EXE" $R/stack-1796952883206-8919 KEEP_MASTER=1
python "$S/render.py" r5-b7-C "$EXE" $R/stack-1796952883206-8919 $WF KEEP_MASTER=1
python "$S/render.py" r5-b2-A "$EXE" $R/stack-1796947486220-8919 KEEP_MASTER=1
python "$S/render.py" r5-b2-C "$EXE" $R/stack-1796947486220-8919 $WF KEEP_MASTER=1
echo item5 done
