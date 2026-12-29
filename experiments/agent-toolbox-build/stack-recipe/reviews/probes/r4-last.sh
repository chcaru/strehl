. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
python -B r4-probes2.py Q.test_1_the_second_name > r4-p5.log 2>&1; echo "exit $?" >> r4-p5.log
N='C:\strehl-scratch\impl\tb-review-stackrecipe-ntfs'; mkdir -p "$(cygpath -u $N)"
STREHL_TEST_TMP=$N TEMP=$N TMP=$N python -B r4-probes.py P.test_3_mark > r4-p3-ntfs.log 2>&1
TREE_OF="$(cygpath -w $S/mend4/scripts)" python -B r4-probes.py P.test_2_book P.test_4_make_by_itself > r4-p-mend.log 2>&1; echo "exit $?" >> r4-p-mend.log
python -B r4-takeout.py "$(cygpath -w $S/lane4)" > r4-takeout.log 2>&1; echo "exit $?" >> r4-takeout.log
python -B mend4/scripts/test-bench-withstack.py > r4-mend-set.log 2>&1; echo "exit $?" >> r4-mend-set.log
L=/c/strehl-scratch/impl/locks; K=$L/queue/$(date +%Y%m%d-%H%M%S)-tb-review-stackrecipe.txt; echo "tb-review-stackrecipe Real, one small made stack, under five minutes" > $K
G=; until [ "$(ls $L/queue | head -1)" = "$(basename $K)" ] && for g in gpu gpu2 gpu3; do mkdir $L/$g.lock 2>/dev/null && { G=$L/$g.lock; break; }; done && [ -n "$G" ]; do sleep 5; done
echo "tb-review-stackrecipe $$" > $G/owner.txt; rm $K; powershell -NoProfile -ExecutionPolicy Bypass -File C:/strehl-scratch/impl/root/mem.ps1 > r4-real.log
BENCH_PROGRAM='G:\strehl-work\help-run\bin\strehl-main-6fb285dc6.exe' STREHL_DECODE_THREADS=4 STREHL_READ_AHEAD_MB=2048 STREHL_PYRAMID_WORKERS=2 python -B lane4/scripts/test-bench-withstack.py -v Real >> r4-real.log 2>&1; echo "exit $?" >> r4-real.log
rm $G/owner.txt; rmdir $G
