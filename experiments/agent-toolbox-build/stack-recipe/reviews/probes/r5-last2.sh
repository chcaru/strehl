. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
until grep -q "^exit" r5-help2.log 2>/dev/null; do sleep 5; done
STREHL_TEST_MADE='G:\strehl-work\tb-review-stackrecipe\made5' python -B r5-takeout.py > r5-takeout.log 2>&1; echo "exit $?" >> r5-takeout.log
L=/c/strehl-scratch/impl/locks; N=$(date -u +%Y%m%dT%H%M%SZ)-tb-review-stackrecipe.txt; K=$L/queue/$N; G=
trap '[ -f "$K" ] && rm "$K"; [ -n "$G" ] && rm -f "$G/owner.txt" && rmdir "$G"' EXIT
echo "tb-review-stackrecipe Real, one small made stack, under five minutes" > $K
room() { powershell -NoProfile -ExecutionPolicy Bypass -File C:/strehl-scratch/impl/root/mem.ps1 | tee r5-mem.log | awk -F'[= ]' '{exit !($2>=14 && $4>=14)}'; }
for i in $(seq 1 240); do
  if ls $L/queue | sort | head -3 | grep -qx "$N" && room; then for g in gpu3 gpu gpu2; do mkdir $L/$g.lock 2>/dev/null && { G=$L/$g.lock; break; }; done; fi
  [ -n "$G" ] && break; sleep 10
done
[ -z "$G" ] && { echo "no place" > r5-real.log; exit 1; }
echo "tb-review-stackrecipe $$ $(date)" > $G/owner.txt; rm $K; cat r5-mem.log > r5-real.log
BENCH_PROGRAM='G:\strehl-work\help-run\bin\strehl-main-6fb285dc6.exe' STREHL_DECODE_THREADS=4 STREHL_READ_AHEAD_MB=2048 STREHL_PYRAMID_WORKERS=2 python -B "$W/scripts/test-bench-withstack.py" -v Real >> r5-real.log 2>&1; echo "exit $?" >> r5-real.log
