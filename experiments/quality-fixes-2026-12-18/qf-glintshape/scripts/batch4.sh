. ./env.sh; O=/g/strehl-work/qf-glintshape
for w in beetle dragonfly scarab; do python full.py $w "U=U(G)" "far=shifted(G,U)" "one=one32(G)"; bash tell.sh $w U far one | grep -v "^("; python linei.py $w U far one; python lines.py $w U far one; done
for w in nine eighteen; do python full.py $w "one=one32(G)"; python hairtell.py $w one=$O/$w/v-one.npy; done
