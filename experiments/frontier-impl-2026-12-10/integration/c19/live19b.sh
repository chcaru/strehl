#!/usr/bin/env bash
# Candidate 19, step 2: the checks on the package (c19\package\Strehl.exe). Cheap to repeat after another merge.
#   live19b.sh <out-subfolder> <phase...>   phases: shots trace strip cross
# shots: off = candidate 18, the twelve fixtures (c18 package2 against the package, the three switches off).
# trace: the calibration's request trace on the stand-in (night 9's input): package2 once, the package off twice
#        and on once; compared line by line afterwards.
# strip: the stand-in's strip with night 9's tile registered: package2, the package off and on (the words, DISK).
# cross: cells a, c, d on with a scratch receiver running (C19_RECEIVER=run), and a and c off (the switches read).
set -u
sub="$1"; shift
X=/c/strehl-scratch/impl/wt/integration/experiments/frontier-impl-2026-12-10
O=/c/strehl-scratch/impl/integration/c19/$sub
W='C:\strehl-scratch\impl\integration\c19\'"$sub"
P18='C:\strehl-scratch\impl\integration\c18\package2\Strehl.exe'
N='C:\strehl-scratch\impl\integration\c19\package\Strehl.exe'
BINS='C:\strehl-scratch\impl\integration\c19\bins'
OFF="--lane-env STREHL_CAP_WORDS=off --lane-env STREHL_REQUEST_QUEUE=off --lane-env STREHL_HOLD_LEAVING=off"
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
mkdir -p "$O/results"
for p in "$@"; do
  while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
  case "$p" in
    shots)
      { echo "== fixtures, the three switches off: c18 package2 against the c19 package ($(date))"
        python -I $X/integration/c18/shots18.py --base $P18 --lane $N --out $O/shots/off --sizes 1680x1800,1440x1800,1060x1800 $OFF
        echo "exit $?"
        python -I $X/integration/c18/shots18.py --base $P18 --lane $N --out $O/shots/off-offer --offer \
          --fixtures plan+step-offer,plan+step-offer-used,plan+step-offer-marked --sizes 1680x1700 $OFF
        echo "exit $?"; } > "$O/results/shots.log" 2>&1 ;;
    trace|strip)
      sc=night9; [ "$p" = strip ] && sc=strip
      { for run in "c18 on 1 $P18" "c19 c19off 1 $N" "c19 c19off 2 $N" "c19 on 1 $N"; do
          set -- $run
          echo "== $sc $1 $2 $3 ($(date))"
          python -I $X/integration/c19/drive19.py "$4" "$W\\standin" "$sc-$1-$2-$3" $sc "$2" "$W\\results\\$sc-$1-$2-$3.json"
          echo "exit $?"
        done; } > "$O/results/$p.log" 2>&1 ;;
    cross)
      { for run in "a on" "c on" "d on" "d on2" "a off" "c off"; do
          set -- $run
          sw=$2; [ "$sw" = on2 ] && sw=on
          echo "== cell $1 $2 ($(date))"
          C19_RECEIVER=run python -I $X/integration/c19/cross19.py "$BINS" "$N" "$W\\cross\\$1-$2" $1 \
            "$W\\results\\cross-$1-$2.json" $sw
          echo "exit $?"
        done; } > "$O/results/cross.log" 2>&1 ;;
  esac
done
echo "ALLDONE $(date)" >> "$O/results/live.log"
