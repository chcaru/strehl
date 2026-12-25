# window:planes form arms... : finish and measure
. ./env.sh; export WIN=${1%:*} NP=${1#*:}; f=$2; shift 2; python fin.py $f "$@"; v=""; for x in "$@"; do v="$v v-${x%%:*}"; done
if [ $WIN = planted ]; then python hairs9.py $v; else python evaluate.py $v | cut -c1-260; python ring12.py $v; [ $WIN = dragonfly ] || python comb2.py $v | grep " over 3" ; fi
