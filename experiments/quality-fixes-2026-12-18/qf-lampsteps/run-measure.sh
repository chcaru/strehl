#!/bin/sh
# qf-lampsteps: measure.py over session 2 (with the planted-gain control) and the owner's captures, one
# capture at a time, three decode workers. Read-only on every capture; outputs in the lane's scratch.
M=/c/strehl-scratch/impl/wt/qf-lampsteps/experiments/quality-fixes-2026-12-18/qf-lampsteps/measure.py
OUT=/c/strehl-scratch/impl/qf-lampsteps/data
# RIG: qf-rigsessions' scratch folder (session 1 and 2 captures), given by the caller.
RIG=${QF_RIGSESSIONS_SCRATCH:?set QF_RIGSESSIONS_SCRATCH to qf-rigsessions' scratch folder}
mkdir -p $OUT/s2
case "$1" in
s2)
  for d in $RIG/s2/caps/stack-*; do
    n=$(basename $d)
    ls $d | grep -q straw || continue
    python $M $d $OUT/s2/$n.npz --workers 3 --plant 1.05 || echo "FAILED $n"
  done
  python $M $RIG/s1/caps/stack-1797799379786-150415 $OUT/s1.npz --workers 3 --plant 1.05 || echo "FAILED s1"
  ;;
owner)
  for n in stack-1796516720085-650 stack-1796555766941-2293 stack-1796268703331-23913 stack-1795460665629-8651 \
           stack-1795713444768-14989 stack-1796648455445-2293; do
    [ -f $OUT/$n.npz ] && continue
    python $M /d/StrehlCaptures/$n $OUT/$n.npz --workers 3 || echo "FAILED $n"
  done
  n=stack-1797591159745-115392
  [ -f $OUT/$n.npz ] || python $M /c/strehl-scratch/impl/rig/caps/night11/product/$n $OUT/$n.npz --workers 3 || echo "FAILED $n"
  ;;
esac
echo done
