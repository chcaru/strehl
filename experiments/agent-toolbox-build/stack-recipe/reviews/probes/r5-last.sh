. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
until grep -q "^exit" r5-help2.log 2>/dev/null; do sleep 5; done
STREHL_TEST_MADE='G:\strehl-work\tb-review-stackrecipe\made5' python -B r5-takeout.py > r5-takeout.log 2>&1; echo "exit $?" >> r5-takeout.log
L=/c/strehl-scratch/impl/locks; K=$L/queue/$(date +%Y%m%d-%H%M%S)-tb-review-stackrecipe.txt; echo "tb-review-stackrecipe Real, one small made stack, under five minutes" > $K
G=; until [ "$(ls $L/queue | head -1)" = "$(basename $K)" ] && for g in gpu gpu2 gpu3; do mkdir $L/$g.lock 2>/dev/null && { G=$L/$g.lock; break; }; done && [ -n "$G" ]; do sleep 5; done
echo "tb-review-stackrecipe $$" > $G/owner.txt; rm $K; powershell -NoProfile -ExecutionPolicy Bypass -File C:/strehl-scratch/impl/root/mem.ps1 > r5-real.log
BENCH_PROGRAM='G:\strehl-work\help-run\bin\strehl-main-6fb285dc6.exe' STREHL_DECODE_THREADS=4 STREHL_READ_AHEAD_MB=2048 STREHL_PYRAMID_WORKERS=2 python -B "$W/scripts/test-bench-withstack.py" -v Real >> r5-real.log 2>&1; echo "exit $?" >> r5-real.log
rm $G/owner.txt; rmdir $G
