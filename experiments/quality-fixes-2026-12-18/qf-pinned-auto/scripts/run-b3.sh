#!/usr/bin/env bash
# qf-pinned-auto batch 3: the head build's arms, then the pre-default build's.
set -u
S=/c/strehl-scratch/impl/qf-pinned-auto
cd "$S/scripts" || exit 2
QFP_EXE='C:\strehl-scratch\impl\qf-pinned-auto\exe-head\strehl.exe' python -I run.py b3-head.txt; e1=$?
echo "head batch exit $e1"
[ "$e1" = 0 ] || exit 1
QFP_EXE='C:\strehl-scratch\impl\qf-pinned-auto\exe-pre\strehl.exe' python -I run.py b3-pre.txt; e2=$?
echo "pre batch exit $e2"
exit "$e2"
