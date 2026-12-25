. ./env.sh; O=/g/strehl-work/qf-glintshape
for w in beetle scarab dragonfly; do
  python full.py $w "form=U(G)" "far=shifted(G,U)" "one=one32(G)"; bash tell.sh $w form far one | grep -v "^("; python linei.py $w form far one 2>/dev/null; [ $w = dragonfly ] || python thinkept.py $w form one; python lines.py $w form far one; echo "=== $w told"
done
for w in nine eighteen; do python full.py $w "form=U(G)" "one=one32(G)"; python hairtell.py $w form=$O/$w/v-form.npy one=$O/$w/v-one.npy; done
for w in beetle scarab dragonfly; do BASE=r4 python full.py $w "over=U(G)"; bash tell.sh $w over form | grep -v "^("; python linei.py $w over form 2>/dev/null;  python lines.py $w over form; echo "=== $w over told"; done
