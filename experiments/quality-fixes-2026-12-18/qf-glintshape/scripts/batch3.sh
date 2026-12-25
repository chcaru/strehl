. ./env.sh; O=/g/strehl-work/qf-glintshape
python full.py scarab "u=T4(G)" "u2=T4(G,least=2)" "u3=T4(G,least=2,only=True)"; bash tell.sh scarab u u2 u3 | grep -v "^("; python linei.py scarab u u2 u3
for w in eighteen nine cross; do python full.py $w "u=T4(G)" "u2=T4(G,least=2)" "u3=T4(G,least=2,only=True)"; done
for w in eighteen nine; do python hairtell.py $w u=$O/$w/v-u.npy u2=$O/$w/v-u2.npy u3=$O/$w/v-u3.npy; done
python cross.py tell u=$O/cross/v-u.npy u2=$O/cross/v-u2.npy u3=$O/cross/v-u3.npy
