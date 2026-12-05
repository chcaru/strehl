#!/bin/sh
# Alignment-only variants of the in-focus solve (stopped after the solve).
cd /c/strehl-scratch/ga-impl
run() {
  tag=$1; shift
  python bench.py "$tag" STREHL_ALIGN_TILES=infocus STREHL_ALIGN_INFOCUS_STOP=1 "STREHL_ALIGN_INFOCUS_REPORT=C:/strehl-scratch/ga-impl/out/$tag/report" "$@" > /dev/null 2>&1
  echo "== $tag $*"
  grep -E "in-focus tiles|scale model|span [1248]:|census, span|in-focus solve" "out/$tag/log.txt" | sed 's/^/   /'
}
run v-subj
run v-subj-track STREHL_ALIGN_SCALE=track
run v-cap25-keep STREHL_ALIGN_CAP=0.25 STREHL_ALIGN_GLINTS=keep
run v-cap25-mask STREHL_ALIGN_CAP=0.25
run v-cap08 STREHL_ALIGN_CAP=0.08
