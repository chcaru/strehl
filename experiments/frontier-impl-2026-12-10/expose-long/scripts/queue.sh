# Lane expose-long: the scarab equal-time pair on today's build, three arms per capture.
#   sh queue.sh <arm> ...   arms: d (default, cache seeded with the product's screened fit), f (default, fresh cache),
#                           nr (restoration off), cpu (default seeded, CPU fold, B7 only)
# One render at a time; render.py takes the GPU lock per render.
set -u
WT=/c/strehl-scratch/impl/wt/expose-long
EXE=$WT/target/release/strehl.exe
R=$WT/experiments/frontier-impl-2026-12-10/expose-long/scripts/render.py
STORE=$WT/experiments/frontier-impl-2026-12-10/restore-gear/results/round5/store-product-screened.json
C=C:/strehl-scratch/impl/rig/caps
declare -A CAP=(
  [B1]=$C/stack-1796946742382-8919 [B2]=$C/stack-1796947486220-8919
  [B5]=$C/stack-1796952361956-8919 [B6]=$C/stack-1796952647213-8919 [B7]=$C/stack-1796952883206-8919
)
for arm in "$@"; do
  for t in B5 B6 B7 B1 B2; do
    case $arm in
      d) python "$R" "$t-d" "$EXE" "${CAP[$t]}" STORE_IN=$STORE ;;
      f) python "$R" "$t-f" "$EXE" "${CAP[$t]}" ;;
      nr) python "$R" "$t-nr" "$EXE" "${CAP[$t]}" STREHL_OPTICAL_RESTORE=off ;;
      cpu) [ "$t" = B7 ] && python "$R" "$t-dcpu" "$EXE" "${CAP[$t]}" STORE_IN=$STORE STREHL_GPU_FOLD=off ;;
    esac
    echo "$arm $t rc=$?"
  done
done
