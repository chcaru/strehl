. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
mkdir -p tmp/w local/appdata store6 home6
export TEMP='G:\strehl-work\tb-review-stackrecipe\tmp\w' TMP='G:\strehl-work\tb-review-stackrecipe\tmp\w' APPDATA='G:\strehl-work\tb-review-stackrecipe\local\appdata'
export STREHL_TEST_TMP='G:\strehl-work\tb-review-stackrecipe\tmp\w' BENCH_STORE='G:\strehl-work\tb-review-stackrecipe\store6' BENCH_HOME='G:\strehl-work\tb-review-stackrecipe\home6' BENCH_LOCKS='C:\strehl-scratch\impl\locks' BENCH_LANE=tb-review-stackrecipe
export BENCH_PROGRAM='G:\strehl-work\help-run\bin\strehl-main-c36fa4aae.exe' BENCH_HISTORY='G:\strehl-work\help-run\bin\strehl-history-main-c36fa4aae.exe'
export STREHL_DECODE_THREADS=4 STREHL_READ_AHEAD_MB=2048 STREHL_PYRAMID_WORKERS=2
python -B "$W/experiments/agent-toolbox-build/with-a-program.py" "$@" > ${OUT:-r6-program}.log 2>&1; echo "exit $?" >> ${OUT:-r6-program}.log
