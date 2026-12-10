#!/usr/bin/env bash
# Frontier rig night, eighth sequence: a second furnace-start series, at 1 s (does the furnace blur a
# short exposure too?). Runs between the lamp series of seq7: waits for lamp series 6 to be moved (the
# third "moved" line of seq7.log), then for the house to read 20.5 C or less (the furnace only starts
# below its set point), then furnace.py: 44 four-shot groups at 1 s ISO 100 f/8 focus 56500 (7.15 s
# each), the heater restored to its found mode at +110 s. The heater is restored AGAIN at the end
# whatever happened (the guard), and verified by fr.py.
# Log: C:/strehl-scratch/frontier/rig/furnace2.log
cd /c/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/rig
S7=/c/strehl-scratch/frontier/rig/seq7.log
until [ "$(grep -a -c ' moved ' $S7 2>/dev/null)" -ge 3 ]; do sleep 5; done
echo "$(date +%H:%M:%S) lamp series 6 moved"
ok=0
while [ "$(date +%H%M)" -lt 0521 ]; do
  t=$(python fr.py heater read 2>&1 | tail -1 | grep -o "'indoor_c': [0-9.]*" | grep -o "[0-9.]*$")
  echo "$(date +%H:%M:%S) indoor ${t:-unread}"
  if python -c "import sys; sys.exit(0 if float('${t:-99}') <= 20.5 else 1)"; then ok=1; break; fi
  sleep 30
done
if [ $ok = 1 ]; then
  python furnace.py stillE-100-1 44 1.0 110
  echo "$(date +%H:%M:%S) furnace.py exit $?"
else
  echo "$(date +%H:%M:%S) house did not cool to 20.5 C by 05:21: test not run"
fi
python fr.py heater restore
[ $ok = 1 ] && python fr.py move stillE-100-1
echo "$(date +%H:%M:%S) sequence 8 done"
