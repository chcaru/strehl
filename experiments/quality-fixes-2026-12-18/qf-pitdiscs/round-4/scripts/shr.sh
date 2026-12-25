. ./env.sh; export WIN=$1 NP=$2; F='"floor":[1e-12,1e-3]'
python end.py Q "T0:{$F}" "T1:{$F,\"shrink\":3,\"passes\":2}" "T2:{$F,\"shrink\":6,\"passes\":2}" "T3:{$F,\"shrink\":3,\"passes\":1}" "T4:{$F,\"shrink\":6,\"passes\":1}" "T5:{$F,\"shrink\":2,\"passes\":1}" "T6:{$F,\"calm\":6000}" | tail -1
rm -f ../run/$1/n6-T?.npy; [ $1 = glinthair ] && python glinthair.py v-T0 v-T1 v-T2 v-T3 v-T4 v-T5 v-T6 2>/dev/null || { python weave4.py v-T0 v-T1 v-T2 v-T3 v-T4 v-T5 v-T6; python rims.py v-T0 v-T1 v-T2 v-T3 v-T4 v-T5 v-T6 | grep torn; }
