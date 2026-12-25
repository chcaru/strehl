# bash judged2.sh <window> <name> ... : the review's own measures (its scripts, kept in this lane's folder) on v-<name>.npy; the first name is the base
. ./env.sh; L=; O=G:/strehl-work/qf-glintshape; [ "$PLANES" = mended ] && L=-long && O=$O/mended; W=$1; shift; F="today=$O/$W/today.npy"; for n in "$@"; do F="$F $n=$O/$W/v-$n.npy"; done
export PYTHONPATH="$PYTHONPATH;G:\\strehl-work\\qf-glintshape\\rev$L"; cd /g/strehl-work/qf-glintshape/rev$L
[ -e ../rev-run$L/out/$W-shape/at.npy ] || python -c "
import sys, os, numpy as np, green; G = green.Green('$W'); d = 'G:/strehl-work/qf-glintshape/rev-run$L/out/$W-shape'; os.makedirs(d, exist_ok=True); np.save(d + '/at.npy', G.at.numpy()); np.save(d + '/T.npy', G.T.numpy())"
python judge.py $W $F | grep -v "largest" | cut -c1-420; python tiles.py $W $F | cut -c1-330; python tornreal.py $W $F; WIN=$W python weaveown2.py $F
