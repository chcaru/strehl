#!/bin/sh
# Lane restore-short, queue 1: the failing cases on candidate 10 and on the 2026-12-09 build, each with a fresh copy
# of the owner's store and choices. Renders one at a time through render.py (GPU lock, memory floor, quiet flag).
R=C:/strehl-scratch/impl/wt/restore-short/experiments/frontier-impl-2026-12-10/restore-short/scripts/render.py
B=C:/strehl-scratch/impl/restore-short/bin
S=C:/strehl-scratch/impl/restore-short/owner-store
ST="STORE_IN=$S/optical-cutoffs.json CHOICES_IN=$S/optical-restore-choices.json"
CAP=$1
shift
for arm in "$@"; do
  tag=${arm%%:*}
  exe=${arm#*:}
  python -I $R $tag $B/$exe $CAP $ST STREHL_RESTORE_PLAN_LOG=1
done
