# Review of lane expose-long: the renders, one at a time (render.py takes the GPU lock per render).
#   sh queue.sh <tag-arm> ...
# arms: d   seeded with the lane's store (restore-gear round 5 product screened fit), as the lane's -d
#       o   seeded with a copy of the owner's store and choices as they were at 12:40 on 2026-12-13
#       nr  restoration off, fresh cache
#       wnr STREHL_PIXEL_SHIFT_OFFSETS=witness (the gate before 2026-12-12) and restoration off, fresh cache
#       wd  witness, seeded with the lane's store
# e.g. sh queue.sh B6-d B7-d
set -u
WT=/c/strehl-scratch/impl/wt/review-expose
SCR=C:/strehl-scratch/impl/review-expose
EXE=$SCR/bin/strehl-cli.exe
R=$WT/experiments/frontier-impl-2026-12-10/reviews/expose-long/scripts/render.py
STORE=$WT/experiments/frontier-impl-2026-12-10/restore-gear/results/round5/store-product-screened.json
OSTORE=$SCR/seed/owner-optical-cutoffs.json
OCHOICE=$SCR/seed/owner-optical-restore-choices.json
C=C:/strehl-scratch/impl/rig/caps
declare -A CAP=(
  [B1]=$C/stack-1796946742382-8919 [B2]=$C/stack-1796947486220-8919
  [B5]=$C/stack-1796952361956-8919 [B6]=$C/stack-1796952647213-8919 [B7]=$C/stack-1796952883206-8919
)
for ta in "$@"; do
  t=${ta%%-*}
  arm=${ta#*-}
  extra=""
  [ "$ta" = "B6-d" ] && extra="COMPACT=0"
  case $arm in
    d) python "$R" "$ta" "$EXE" "${CAP[$t]}" STORE_IN=$STORE $extra ;;
    o) python "$R" "$ta" "$EXE" "${CAP[$t]}" STORE_IN=$OSTORE CHOICES_IN=$OCHOICE ;;
    nr) python "$R" "$ta" "$EXE" "${CAP[$t]}" STREHL_OPTICAL_RESTORE=off ;;
    wnr) python "$R" "$ta" "$EXE" "${CAP[$t]}" STREHL_PIXEL_SHIFT_OFFSETS=witness STREHL_OPTICAL_RESTORE=off ;;
    wd) python "$R" "$ta" "$EXE" "${CAP[$t]}" STREHL_PIXEL_SHIFT_OFFSETS=witness STORE_IN=$STORE ;;
    *) echo "unknown arm $arm"; false ;;
  esac
  echo "$ta rc=$?"
done
