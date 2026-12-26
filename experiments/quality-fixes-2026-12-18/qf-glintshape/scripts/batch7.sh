. ./env.sh; O=/g/strehl-work/qf-glintshape
for w in eighteen cross; do python full.py $w "a=T4(G,least=2,reach=16,h2=.05)" "b=T4(G,least=1,reach=16,h2=.05)" "c=T4(G,least=1,reach=16,h2=.05,ramp=(.3,.6))"; done
python hairtell.py eighteen a=$O/eighteen/v-a.npy b=$O/eighteen/v-b.npy c=$O/eighteen/v-c.npy; python cross.py tell a=$O/cross/v-a.npy b=$O/cross/v-b.npy c=$O/cross/v-c.npy
python full.py scarab "a=T4(G,least=2,reach=16,h2=.05)" "b=T4(G,least=1,reach=16,h2=.05)" "c=T4(G,least=1,reach=16,h2=.05,ramp=(.3,.6))"; bash tell.sh scarab a b c | grep -v "^("; python linei.py scarab a b c
