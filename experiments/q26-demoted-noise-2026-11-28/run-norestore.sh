#!/bin/sh
# The harness's six renders with STREHL_OPTICAL_RESTORE=off in BOTH arms (the harness strips
# STREHL_* from its environment, so it cannot do this), then the harness scores them (--reuse).
Q=/c/strehl-scratch/q26n
R=/c/dev/blog/death-of-software/projects/strehl/experiments/q26-demoted-members-2026-11-28/render-one.py
H=/c/dev/blog/death-of-software/projects/strehl/scripts/second-subject.py
S='D:\StrehlCaptures\stack-1795860804269-14989'
NEW='C:\strehl-scratch\q26n\target\release\strehl.exe'
O='C:\strehl-scratch\q26n\h-relative-nr'
SW=$1
for arm in default switch; do
  for part in full odd even; do
    label=gpu-$arm; par=""
    [ $part != full ] && label=$label-$part && par="STREHL_FRAME_PARITY=$part"
    extra=""
    [ $arm = switch ] && extra="$SW"
    python "$R" "$NEW" "$S" "$O" $label STREHL_OPTICAL_RESTORE=off $par $extra
    rm -rf "$Q/h-relative-nr/cache-$label"
  done
done
python "$H" "$S" --switch "$SW" --out "$O" --fold gpu --cli "$NEW" --reuse --keep > $Q/h-relative-nr.out 2>&1
echo norestore exit $?
