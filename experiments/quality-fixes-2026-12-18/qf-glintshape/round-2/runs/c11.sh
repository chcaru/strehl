. ./env.sh; O=/g/strehl-work/qf-glintshape; FORM="T4(G,least=2,far=1,reach=16,a=.1,broad=1.2,inplane=(.1,.3),rival=(1.5,2.5))"
for w in ${1:-scarab cross eighteen nine beetle dragonfly}; do echo "=== $w"
[ -e $O/$w/pair/cure.pt ] || python pair.py read $w cure
python pair.py read $w "P@0=$FORM" | tail -1; python pair.py make $w "p4=order='cure'" "P=form='P'" "Pover=form='P',order='cure over'" | tail -1
python after.py $w today:lowpass:4:T p4:layer:8:R P:lowpass:4:PL P:layer:4:PG
case $w in
cross) python cross.py tell $(for n in p4 T R P PL PG; do echo $n=$O/cross/v-$n.npy; done) 2>/dev/null;;
nine|eighteen) python hairtell.py $w $(for n in form p4 T R P PL PG; do echo $n=$O/$w/v-$n.npy; done) 2>/dev/null;;
*) bash judged2.sh $w T R P PL PG p4 form; bash tell.sh $w T R P PL | grep -v "^(\|new:\|carried" | cut -c1-330;;
esac; done; echo all told
