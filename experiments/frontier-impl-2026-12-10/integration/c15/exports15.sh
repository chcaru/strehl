#!/usr/bin/env bash
# Candidate 15, check 3: off is free and identical. One ticked batch per arm (desk15.py: candidate 14's 12
# presets and the owner's three image presets, Print ticked) on a fresh scratch copy of the owner's run, each a
# headless desktop with scratch state; then cmp15.py against candidate 14's batch.
set -u
S=/c/strehl-scratch/impl/integration/c15
X=C:/strehl-scratch/impl/integration/c15/x
RUN='C:\Users\chris\Pictures\Strehl\strehl-1796517716087-30520-0'
C14=C:/strehl-scratch/impl/integration/c14/package/Strehl.exe
C15=C:/strehl-scratch/impl/integration/c15/package/Strehl.exe
mkdir -p $S/x
arm() { # name exe args...
  local name=$1; shift
  while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
  echo "== $name $(date)"
  python -I $S/desk15.py "$@" > $S/x/$name.log 2>&1
  echo "   exit $? $(date)"
}
arm c14-gm  $C14 $X/c14-gm  "$RUN" plain RELIEF=none STREHL_GAIN_MAP=on
arm c15-gm  $C15 $X/c15-gm  "$RUN" plain RELIEF=none STREHL_GAIN_MAP=on
arm c15-gm-r0 $C15 $X/c15-gm-r0 "$RUN" plain RELIEF=0 STREHL_GAIN_MAP=on
arm c15-gm-r005 $C15 $X/c15-gm-r005 "$RUN" plain RELIEF=0.05 STREHL_GAIN_MAP=on
arm c14-def $C14 $X/c14-def "$RUN" plain RELIEF=none
arm c15-def $C15 $X/c15-def "$RUN" plain RELIEF=none
arm c15-def-r0 $C15 $X/c15-def-r0 "$RUN" plain RELIEF=0
for pair in "c14-gm c15-gm same" "c14-gm c15-gm-r0 same" "c14-gm c15-gm-r005 differ" "c14-def c15-def same" "c14-def c15-def-r0 same"; do
  set -- $pair
  echo "== cmp $1 $2 $3"
  python -I $S/cmp15.py $X/$1/run $X/$2/run $3 > $S/x/cmp-$1-$2.log 2>&1
  echo "   exit $?"
  tail -1 $S/x/cmp-$1-$2.log
done
echo DONE
