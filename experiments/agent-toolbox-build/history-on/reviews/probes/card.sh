#!/bin/bash
# card.sh <command...>: one turn on the card
L=/c/strehl-scratch/impl/locks; t=$L/queue/$(date +%Y%m%d-%H%M%S)-tb-review-history-on.txt; echo "tb-review-history-on $(date)" > $t; slot=
trap 'rm -f "$t"; [ -n "$slot" ] && rm -f "$slot/owner.txt" && rmdir "$slot"' EXIT
n=0
while [ -z "$slot" ]; do
  if [ ! -e $L/quiet.flag ] && ls $L/queue | sort | head -2 | grep -q "$(basename $t)"; then
    for s in gpu gpu2; do if mkdir $L/$s.lock 2>/dev/null; then slot=$L/$s.lock; echo "tb-review-history-on $(date)" > $slot/owner.txt; break; fi; done
  fi
  [ -z "$slot" ] && { n=$((n+1)); [ $n -gt 360 ] && exit 97; sleep 10; }
done
echo "card slot $slot after $n waits"; "$@"
