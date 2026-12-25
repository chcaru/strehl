. ./env.sh; O=/g/strehl-work/qf-glintshape
for w in cross nine eighteen; do python pair.py read $w cure "q1@0=T4(G,least=2,far=1,reach=16,a=.25)" "q2@0=T4(G,least=2,far=1,reach=16,a=0)"; python pair.py make $w "p4=order='cure'" "q1=form='q1'" "q2=form='q2'"; done
python cross.py tell $(for n in form p4 q1 q2; do echo $n=$O/cross/v-$n.npy; done)
for w in nine eighteen; do python hairtell.py $w $(for n in form p4 q1 q2; do echo $n=$O/$w/v-$n.npy; done); done
echo all told
