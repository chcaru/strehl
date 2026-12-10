#!/bin/sh
# Restore variant for one stack: sh restore.sh <name>   (needs <name>-den-cnn-odd.npy from the denoise chain)
set -e
n=$1
O=C:/strehl-scratch/frontier/learned/out; W=C:/strehl-scratch/frontier/learned/work; M=C:/strehl-scratch/frontier/learned/models
cd "$(dirname "$0")"
python train.py $n-res-cnn --a $O/$n-fold-odd/master.tiff --b $O/$n-fold-even/master.tiff --ta $O/$n-def-odd/master.tiff --tb $O/$n-def-even/master.tiff --kind cnn --iters ${2:-6000}
python infer.py $M/$n-res-cnn.pt --a $O/$n-fold-odd/master.tiff --b $O/$n-fold-even/master.tiff --fallback $O/$n-def-odd/master.tiff --out $W/$n-res-cnn-odd.npy
# the engine's restoration as a radial gain, measured on TRAIN blocks against the independent half
python score2.py results-$n-gain.json --train --x $O/$n-fold-odd/master.tiff --y $O/$n-fold-even/master.tiff --est def=$O/$n-def-odd/master.tiff
python match.py results-$n-gain.json $O/$n-fold-odd/master.tiff $W/$n-foldG-odd.npy
python match.py results-$n-gain.json $W/$n-v3-odd.npy $W/$n-denG-odd.npy
python match.py results-$n-gain.json $W/$n-dct-odd.npy $W/$n-dctG-odd.npy
python score2.py results-$n-restore.json --x $O/$n-def-odd/master.tiff --y $O/$n-def-even/master.tiff --mx $O/$n-fold-odd/master.tiff --my $O/$n-fold-even/master.tiff --est res=$W/$n-res-cnn-odd.npy denG=$W/$n-denG-odd.npy dctG=$W/$n-dctG-odd.npy foldG=$W/$n-foldG-odd.npy
