# Lane expose-long, night 5, second queue: the other A and B repeats with the restoration off, so both arms have
# three unrestored repeats (the restoration fits its own cutoff on each beetle stack).
#   sh n5_queue2.sh <exe> <store copy>
set -u
EXE=$1
STORE=$2
R=/c/strehl-scratch/impl/wt/expose-long/experiments/frontier-impl-2026-12-10/expose-long/scripts/n5_render.py
ARMS=C:/strehl-scratch/impl/expose-long/arms
for a in A2 B2 A3 B3; do
  python "$R" "$a-nr" "$EXE" "$ARMS/$a" STORE_IN=$STORE STREHL_OPTICAL_RESTORE=off
  echo "$a-nr rc=$?"
done
