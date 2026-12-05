#!/bin/sh
# GA controls: the census plant on the scarab; the wing (non-specular second subject) ordinary vs in-focus.
cd /c/strehl-scratch/ga-impl
python bench.py plant STREHL_ALIGN_TILES=infocus STREHL_ALIGN_INFOCUS_STOP=1 STREHL_ALIGN_CENSUS_PLANT=60:0.5:0 > /dev/null 2>&1
echo "== plant"; grep -E "plant|census, span" out/plant/log.txt
WING=D:/StrehlCaptures/stack-1795860804269-14989
BENCH_RUN=$WING python bench.py wing-base STREHL_PLACEMENT_CHECK=on
BENCH_RUN=$WING python bench.py wing-ga STREHL_ALIGN_TILES=infocus STREHL_PLACEMENT_CHECK=on STREHL_ALIGN_INFOCUS_REPORT=C:/strehl-scratch/ga-impl/out/wing-ga/report
for t in wing-base wing-ga; do echo "== $t"; grep -E "in-focus tiles|scale model|span [1248]:|census, span|in-focus solve|placement check|coverage      :|^total" out/$t/log.txt | head -20; done
