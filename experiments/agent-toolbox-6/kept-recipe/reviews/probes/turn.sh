#!/bin/bash
# ticket, one of the card's slots, the job, both given back: bash turn.sh <job...>
L=/c/strehl-scratch/impl/locks; T=$L/queue/$(date +%Y%m%d-%H%M%S)-tb-review-kept-recipe.txt; SLOT=
give() { [ -n "$SLOT" ] && rm -f "$SLOT/owner.txt" && rmdir "$SLOT"; rm -f "$T"; }
trap give EXIT
echo tb-review-kept-recipe > "$T"
for i in $(seq 1 100); do
  if [ ! -e $L/quiet.flag ] && ls $L/queue | sort | head -3 | grep -qx "$(basename "$T")"; then
    for s in gpu3 gpu2 gpu; do mkdir $L/$s.lock 2>/dev/null && { SLOT=$L/$s.lock; echo "tb-review-kept-recipe $(date +%H:%M)" > "$SLOT/owner.txt"; break; }; done
  fi
  [ -n "$SLOT" ] && break; sleep 5
done
[ -z "$SLOT" ] && { echo "no turn"; exit 1; }
"$@"
