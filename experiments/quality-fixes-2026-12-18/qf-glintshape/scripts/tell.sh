# bash tell.sh <window> <name> ... : lines A, B, E and the weave of pictures v-<name>.npy
. ./env.sh; O=/g/strehl-work/qf-glintshape; [ "$PLANES" = mended ] && O=$O/mended; W=$1; shift; F=""; for n in "$@"; do F="$F $n=$O/$W/v-$n.npy"; done
python lineab.py $W $F; python edges.py $W $F; python weavetell.py $W $F
