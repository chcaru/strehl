#!/usr/bin/env bash
# Candidate 20, step 2 (rule 51) on one command, only after the root has set quiet.flag and said go:
#   bash run-step2.sh [part ...]
# parts, in the default order:
#   gain-gpu-warm   (a) gain term off/on, product + ladder, GPU fold, later render: 1 warm-up per arm, 3 pairs
#   gain-gpu-cold   (a) the same, first render (fresh cache each), 2 pairs
#   gain-cpu-warm   (a) CPU fold, later render, product + ladder, 2 pairs
#   gain-cpu-cold   (a) CPU fold, first render, product only, 2 pairs
#   preload         (b) candidate 19 against candidate 20, product, read-ahead unset (3072 MiB) and 2048, GPU and
#                       CPU fold, later render, 3 pairs
#   coldcheck       (c) the method's control: a robocopy /J copy reads slower the first time than the second
#   arw-cold        (c) candidate 19 against 20 on the plain ARW stack, a fresh unbuffered copy per render, 3 pairs
#   arw-warm        (c) the same on one copy after a warm-up per arm, 3 pairs
#   smooth          (d) the desktop: capture, develop, ladder and sweep cells, candidate 19 against 20
#   cpu-identity    not a timing: off = candidate 19 on the CPU fold of night 11's product (batch-2.txt), run first
#                   (its hashes land in c20\render\renders.txt)
# Each part writes its own folder under c20\step2\ (an earlier one is renamed with its time) and lines in
# c20\step2.log. A timing part that stops early (input, Wow.exe, the flag removed, memory under 10 GB) is marked
# incomplete in its summary.json and the parts after it are not started (rules 54 and 55).
set -u
C=/c/strehl-scratch/impl/integration/c20
W='C:\strehl-scratch\impl\integration\c20\step2'
[ -e /c/strehl-scratch/impl/locks/quiet.flag ] || { echo "no quiet.flag: step 2 runs only under the root's flag"; exit 3; }
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
parts="${*:-cpu-identity gain-gpu-warm gain-gpu-cold gain-cpu-warm gain-cpu-cold preload coldcheck arw-cold arw-warm smooth}"
T="python -I $C/timing20.py"
mkdir -p "$C/step2"
for p in $parts; do
  [ -d "$C/step2/$p" ] && mv "$C/step2/$p" "$C/step2/$p-$(date +%Y%m%d-%H%M%S)"
  echo "== $p start $(date '+%F %T')" >> "$C/step2.log"
  case "$p" in
    gain-gpu-warm) $T gain-gpu --out "$W\\$p" --repeats 3 --flag-is-mine ;;
    gain-gpu-cold) $T gain-gpu --out "$W\\$p" --repeats 2 --cold --flag-is-mine ;;
    gain-cpu-warm) $T gain-cpu --out "$W\\$p" --repeats 2 --flag-is-mine ;;
    gain-cpu-cold) $T gain-cpu --out "$W\\$p" --repeats 2 --cold --stacks product --flag-is-mine ;;
    preload)       $T preload --out "$W\\$p" --repeats 3 --flag-is-mine ;;
    coldcheck)     $T coldcheck --out "$W\\$p" --repeats 2 --flag-is-mine ;;
    arw-cold)      $T arw --out "$W\\$p" --repeats 3 --cold --flag-is-mine ;;
    arw-warm)      $T arw --out "$W\\$p" --repeats 3 --flag-is-mine ;;
    cpu-identity)  python -I "$C/render20.py" "$C/batch-2.txt" --flag-is-mine ;;
    smooth)        python -I "$C/smooth20.py" "$W\\$p" --flag-is-mine capture develop ladder sweep ;;
    *) echo "unknown part $p" ;;
  esac >> "$C/step2.log" 2>&1
  ec=$?
  echo "== $p exit $ec $(date '+%F %T')" >> "$C/step2.log"
  if [ "$p" != smooth ] && [ "$p" != cpu-identity ]; then
    python -I -c "import json,sys; s=json.load(open(sys.argv[1])); sys.exit(0 if s.get('complete') else 1)" \
      "$W\\$p\\summary.json" || { echo "== $p incomplete: later parts not started" >> "$C/step2.log"; exit 4; }
  fi
done
echo "ALLDONE $(date '+%F %T')" >> "$C/step2.log"
