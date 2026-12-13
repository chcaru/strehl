#!/bin/sh
# Lane step-gap: arm renders one after another (render.py takes a ticket per render), restoration off.
# usage: queue.sh <batch> ...   batches: k2 k5 k10 k3 k7 (all phases of that step multiple), or a list of arm tags
E=C:/strehl-scratch/impl/wt/integration/target/release/strehl.exe
A=C:/strehl-scratch/impl/step-gap/arms
S=C:/strehl-scratch/impl/step-gap/scripts
L=C:/strehl-scratch/impl/step-gap/logs/queue.log
r() { python -I $S/render.py "$1-nr" "$E" "$A/$1" STREHL_OPTICAL_RESTORE=off; echo "$1-nr exit $? $(date -Is)" >> $L; }
for b in "$@"; do
  case $b in
    k2|k3|k5|k7|k10) k=${b#k}; p=0; while [ $p -lt $k ]; do r k${k}p$p; p=$((p+1)); done ;;
    *) r $b ;;
  esac
done
echo "queue-done $* $(date -Is)" >> $L
