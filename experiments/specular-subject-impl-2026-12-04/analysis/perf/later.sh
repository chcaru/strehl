#!/bin/sh
# Rule 51 for GH1 and GT1: later renders (map cached), GPU and CPU fold, against the same build with the switch off.
cd /c/strehl-scratch/perf
C=C:/strehl-scratch/perf/cli-q.exe
GH=STREHL_HIGHLIGHT_SHIFT=fallback
GT=STREHL_TONE_GROUND=key
for rep in 1 2; do
  python run.py s-lat-off-$rep scarab later $C
  python run.py s-lat-gh1-$rep scarab later $C $GH
  python run.py s-lat-gt1-$rep scarab later $C $GT
  python run.py s-lat-both-$rep scarab later $C $GH $GT
  python run.py w-lat-off-$rep wing later $C
  python run.py w-lat-both-$rep wing later $C $GH $GT
  rm -f runs/*/*.tiff
done
python run.py s-cpu-off scarab later $C STREHL_GPU_FOLD=off
python run.py s-cpu-both scarab later $C STREHL_GPU_FOLD=off $GH $GT
rm -f runs/*/*.tiff
python run.py w-cpu-off wing later $C STREHL_GPU_FOLD=off
python run.py w-cpu-both wing later $C STREHL_GPU_FOLD=off $GH $GT
rm -f runs/*/*.tiff
echo done
