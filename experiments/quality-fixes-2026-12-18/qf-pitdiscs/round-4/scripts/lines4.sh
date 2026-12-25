# lines4.sh <window> <planes> <v-name> ... : the reviewer's lines 1, 2, 4, 5, the clump line, new weave, torn rims
. ./env.sh; export WIN=$1 NP=$2; shift 2; c=""; for v in $*; do c="$c ${v#v-}=out/$v.npy"; done
python evaluate.py $* | cut -c1-270; python ring12.py $* | sed 's/| red.*//'; [ -e ../run/$WIN/out/v-c3.npy ] || cp ../run/$WIN/out/v-c2.npy ../run/$WIN/out/v-c3.npy; python comb2.py $* my-rule | grep " over 3" | grep "v-\|my-rule"; python weave4.py $*; python rims.py $* | grep torn; python rev/clumps.py $c | sed 's/| new px.*//'
