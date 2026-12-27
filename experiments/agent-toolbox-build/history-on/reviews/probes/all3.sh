source /g/strehl-work/tb-review-history-on/env.sh; cd /g/strehl-work/tb-review-history-on; export ALL=1 BENCH_PROGRAM=G:/strehl-work/tb-review-history-on/bin/head/strehl.exe BENCH_HISTORY=G:/strehl-work/tb-review-history-on/bin/head/strehl-history.exe
for m in kept-master classes gone-master; do bash card.sh python -B probes/mutpy.py $m > logs/all-$m.txt 2>&1; done
