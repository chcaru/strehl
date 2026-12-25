# WIN NP names: every figure of the five lines that one window can give, by the reviewer's scripts
v=""; for n in "$@"; do v="$v v-$n"; done
if [ $WIN = planted ]; then python hairs9.py $v; else python evaluate.py $v; python comb2.py $v | grep " over" ; fi
