#!/usr/bin/env bash
# Candidate 19, step 1: the checks on the test build (c19/build/Strehl.exe, release, not the package).
#   live19.sh <phase...>   phases: shots trace cross
# shots: off = candidate 18, the twelve fixtures (c18 package2 against this build with the three switches off).
# trace: the calibration's request trace on the stand-in (night 9's input), c18 package2 twice, this build off twice
#        and on once; host_requests compared line by line afterwards.
# cross: the cross cells a, b, c on, twice each.
set -u
X=/c/strehl-scratch/impl/wt/integration/experiments/frontier-impl-2026-12-10
O=/c/strehl-scratch/impl/integration/c19
P18='C:\strehl-scratch\impl\integration\c18\package2\Strehl.exe'
N='C:\strehl-scratch\impl\integration\c19\build\Strehl.exe'
BINS='C:\strehl-scratch\impl\integration\c19\bins'
OFF="--lane-env STREHL_CAP_WORDS=off --lane-env STREHL_REQUEST_QUEUE=off --lane-env STREHL_HOLD_LEAVING=off"
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
mkdir -p "$O/results"
for p in "$@"; do
  while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
  case "$p" in
    shots)
      { echo "== fixtures, the three switches off: c18 package2 against c19 ($(date))"
        python -I $X/integration/c18/shots18.py --base $P18 --lane $N --out $O/shots/off --sizes 1680x1800,1440x1800,1060x1800 $OFF
        echo "exit $?"
        python -I $X/integration/c18/shots18.py --base $P18 --lane $N --out $O/shots/off-offer --offer \
          --fixtures plan+step-offer,plan+step-offer-used,plan+step-offer-marked --sizes 1680x1700 $OFF
        echo "exit $?"; } > "$O/results/shots.log" 2>&1 ;;
    trace)
      { for run in "c18 on 1 $P18" "c19 c19off 1 $N" "c18 on 2 $P18" "c19 c19off 2 $N" "c19 on 1 $N"; do
          set -- $run
          echo "== $1 $2 $3 ($(date))"
          python -I $X/integration/c19/drive19.py "$4" "C:\\strehl-scratch\\impl\\integration\\c19\\standin" "n9-$1-$2-$3" \
            night9 "$2" "C:\\strehl-scratch\\impl\\integration\\c19\\results\\n9-$1-$2-$3.json"
          echo "exit $?"
        done; } > "$O/results/trace.log" 2>&1 ;;
    cross)
      { for c in a b c; do for i in 1 2; do
          echo "== cell $c run $i ($(date))"
          python -I $X/integration/c19/cross19.py "$BINS" "$N" "C:\\strehl-scratch\\impl\\integration\\c19\\cross\\$c$i" "$c" \
            "C:\\strehl-scratch\\impl\\integration\\c19\\results\\cross-$c-$i.json" on
          echo "exit $?"
        done; done; } > "$O/results/cross.log" 2>&1 ;;
  esac
done
echo "ALLDONE $(date)" >> "$O/results/live.log"
