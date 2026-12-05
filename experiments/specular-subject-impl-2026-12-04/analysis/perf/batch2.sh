#!/bin/sh
# Rule 51 for the defaults: closing renders, new build, all on (no journal / follower's journal) and all off; identity of off.
cd /c/strehl-scratch/perf
D=C:/strehl-scratch/perf/cli-d.exe
Q=C:/strehl-scratch/perf/cli-q.exe
OFF="STREHL_ALIGN_TILES=off STREHL_HIGHLIGHT_SHIFT=refuse STREHL_TONE_GROUND=off"
python follow.py wing $D
for rep in 1 2; do
  for s in scarab wing; do
    t=$(echo $s | cut -c1)
    python run.py $t-cl-on-$rep $s closing $D
    python run.py $t-cl-onj-$rep $s journal $D
    python run.py $t-cl-off-$rep $s closing $D $OFF
    rm -f runs/$t-cl-*-$rep/*.tiff
  done
done
# identity: the new build with every switch off against the build before the defaults, later render
python run.py s-id-old scarab later $Q
python run.py s-id-new scarab later $D $OFF
python run.py w-id-old wing later $Q
python run.py w-id-new wing later $D $OFF
echo done
