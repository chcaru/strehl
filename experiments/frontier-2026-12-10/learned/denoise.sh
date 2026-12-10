#!/bin/sh
# Denoise variant for one stack: sh denoise.sh <name> [kind] [iters]
# train on the fold-only halves' TRAIN blocks, apply to the odd half, tune and apply the DCT baseline, score on TEST blocks.
set -e
n=$1; kind=${2:-cnn}; iters=${3:-6000}
O=C:/strehl-scratch/frontier/learned/out; W=C:/strehl-scratch/frontier/learned/work; M=C:/strehl-scratch/frontier/learned/models
cd "$(dirname "$0")"
mkdir -p $W
python train.py $n-den-$kind --a $O/$n-fold-odd/master.tiff --b $O/$n-fold-even/master.tiff --kind $kind --iters $iters
python infer.py $M/$n-den-$kind.pt --a $O/$n-fold-odd/master.tiff --b $O/$n-fold-even/master.tiff --out $W/$n-den-$kind-odd.npy
if [ ! -f $W/$n-dct-odd.npy ]; then python dct.py --a $O/$n-fold-odd/master.tiff --b $O/$n-fold-even/master.tiff --out $W/$n-dct-odd.npy --tune; fi
python score2.py results-$n-denoise-$kind.json --x $O/$n-fold-odd/master.tiff --y $O/$n-fold-even/master.tiff --est $kind=$W/$n-den-$kind-odd.npy dct=$W/$n-dct-odd.npy
