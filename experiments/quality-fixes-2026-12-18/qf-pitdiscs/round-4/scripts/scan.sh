. ./env.sh; ARMS="Q,h12=.5 Q,h12=.35 Q,h12=.5,h13=.1 Q,h12=.35,h13=.1 Q,power=8 Q,power=4"
for w in glinthair scarab; do export WIN=$w NP=182; rm -f ../run/$w/out/s-Q,dead* ../run/$w/out/s-Q,h02*; python q3.py $ARMS | tail -6; i=0; for a in $ARMS; do i=$((i+1)); python end.py $a "K1$i:{\"shrink\":3,\"passes\":2}"; rm ../run/$w/out/s-$a.pt; done; done
WIN=glinthair NP=182 python glinthair.py v-S5 v-K11 v-K12 v-K13 v-K14 v-K15 v-K16 2>/dev/null
WIN=scarab NP=182 python evaluate.py v-S5 v-K11 v-K12 v-K13 v-K14 v-K15 v-K16 | cut -c1-200; echo finished
