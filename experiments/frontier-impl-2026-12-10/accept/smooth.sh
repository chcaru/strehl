#!/bin/bash
# Part B smoothness: check-smoothness.py traced launches, offscreen, before (A) and after (B) interleaved.
# Flight: the default Capture script (drag the plane strip, zoom and pan the plane picture), 1680x1050, A B B A A B.
# Plan: plan+program, a pressed scrub across the warm-up slider (the plan column and the pre-flight strip are laid
# out every frame), 1440x1700, A B B A. Idle and load are read before each run; it stops if the PC was used.
S=/c/strehl-scratch/impl/accept
A=$S/bin/before/strehl-ui.exe
B=$S/bin/after-final/strehl-ui.exe
H=/c/strehl-scratch/impl/wt/accept/experiments/frontier-impl-2026-12-10/accept
cd /c/strehl-scratch/impl/wt/accept
check() {
  python -c "
import ctypes,psutil,sys
class L(ctypes.Structure): _fields_=[('cbSize',ctypes.c_uint),('dwTime',ctypes.c_uint)]
l=L(); l.cbSize=ctypes.sizeof(l); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(l))
idle=(ctypes.windll.kernel32.GetTickCount()-l.dwTime)/1000
wow=any((p.info['name'] or '').lower()=='wow.exe' for p in psutil.process_iter(['name']))
cpu=psutil.cpu_percent(interval=2)
print('idle %.0f s, wow %s, cpu %.1f %%' % (idle, wow, cpu))
sys.exit(1 if idle < 600 or wow else 0)"
}
run() { # name exe fixture size script
  echo -n "$1: "; check || { echo "STOP: PC in use"; exit 3; }
  python -I scripts/check-smoothness.py run --exe "$2" --out "C:/strehl-scratch/impl/accept/smooth/$1" \
    --capture-fixture "$3" --size "$4" ${5:+--script $5} > "$S/smooth/$1.out" 2>&1
  echo "  exit $?"
}
i=0
for arm in A B B A A B; do i=$((i+1)); exe=$A; [ $arm = B ] && exe=$B; run "flight-$i-$arm" $exe flight 1680x1050; done
i=0
for arm in A B B A; do i=$((i+1)); exe=$A; [ $arm = B ] && exe=$B; run "plan-$i-$arm" $exe plan+program 1440x1700 $H/plan-slider-script.json; done
echo smooth done
