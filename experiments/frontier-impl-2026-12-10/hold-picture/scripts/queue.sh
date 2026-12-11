#!/bin/sh
# Lane hold-picture: every render, one after another through the GPU queue (render.py takes a ticket per render).
IN=C:/strehl-scratch/impl/hold-picture/in
S=C:/strehl-scratch/impl/wt/hold-picture/experiments/frontier-impl-2026-12-10/hold-picture/scripts
for t in "$@"; do
  echo "== $t $(date +%H:%M:%S)"
  python $S/render.py "$t" "$IN/$t"
  echo "exit $? $t $(date +%H:%M:%S)"
done
echo queue-done "$@"
