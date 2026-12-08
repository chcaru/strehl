#!/usr/bin/env bash
# rims lane: the final frame-anchored runs (anchor.py, summarize.py), four at a time, BLAS at 4
# threads each, each start waiting while another lane holds host-quiet.lock.
#   bash run-anchor.sh <scratch dir>     (configs <name>-cfg*.json there, see rims.md)
set -u
cd "$1"
R=$(cd "$(dirname "$0")" && pwd)
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
run() {
  while [ -f C:/strehl-scratch/sw/locks/host-quiet.lock ]; do sleep 60; done
  python "$R/anchor.py" "$1.json" "$2.json" > "$2.log" 2>&1 \
    && python "$R/summarize.py" "$2.json" core ring ring_edge ring_disc ring_clear core_edge core_other > "$2.txt"
  echo "done $?" >> "$2.log"
}
run s1-cfg-b s1-final-b & run s1-cfg-w s1-final-w & run s26-cfg-b s26-final-b & run s26-cfg-w s26-final-w &
wait
run s26-cfg-loss s26-final-loss & run s2-cfg s2-final & run b8-cfg b8-final & run s26-cfg-all s26-final-all &
wait
echo "all done $(date +%H:%M:%S)"
