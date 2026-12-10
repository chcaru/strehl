#!/bin/sh
# Apply a model trained elsewhere to a stack's odd half and score it beside the stack's own model.
#   sh cross.sh <stack name> <model name> [<model name> ...]      (models in <scratch>/models/<model name>.pt)
set -e
n=$1; shift
O=C:/strehl-scratch/frontier/learned/out; W=C:/strehl-scratch/frontier/learned/work; M=C:/strehl-scratch/frontier/learned/models
cd "$(dirname "$0")"
est="own=$W/$n-den-cnn-odd.npy"
for m in "$@"; do
  python infer.py $M/$m.pt --a $O/$n-fold-odd/master.tiff --b $O/$n-fold-even/master.tiff --out $W/$n-by-$m-odd.npy
  est="$est $m=$W/$n-by-$m-odd.npy"
done
python score2.py results-$n-cross.json --x $O/$n-fold-odd/master.tiff --y $O/$n-fold-even/master.tiff --est $est
