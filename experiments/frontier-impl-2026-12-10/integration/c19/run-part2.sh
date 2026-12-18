#!/usr/bin/env bash
# Candidate 19, part 2 on one command, only after the root has set quiet.flag and said go:
#   bash run-part2.sh [cell ...]   (default: every cell)
# Runs smooth19.py, every cell, B = c18\package2, N = c19\package, into c19\part2 (a fresh folder each time: an
# earlier one is renamed with its time). The log is c19\part2.log; each cell writes c19\part2\<cell>\summary.json.
set -u
O=/c/strehl-scratch/impl/integration/c19
X=/c/strehl-scratch/impl/wt/integration/experiments/frontier-impl-2026-12-10/integration/c19
[ -e /c/strehl-scratch/impl/locks/quiet.flag ] || { echo "no quiet.flag: part 2 runs only under the root's flag"; exit 3; }
[ -d "$O/part2" ] && mv "$O/part2" "$O/part2-$(date +%Y%m%d-%H%M%S)"
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
unset C19_DRY C19_N_EXE C19_DELAY C19_RECEIVER
python -I "$X/smooth19.py" 'C:\strehl-scratch\impl\integration\c19\part2' --flag-is-mine "$@" > "$O/part2.log" 2>&1
echo "exit $?" >> "$O/part2.log"
