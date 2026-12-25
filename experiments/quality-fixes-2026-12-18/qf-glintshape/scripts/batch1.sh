. ./env.sh; O=/g/strehl-work/qf-glintshape
python prep.py cross | tail -1
for w in eighteen nine cross; do python full.py $w "c=R3(G)" "e=R3(G,allow=.25,h=.8)" "s=R3(G,s=.5,allow=.25,h=.8)"; done
for w in eighteen nine; do python hairtell.py $w c=$O/$w/v-c.npy e=$O/$w/v-e.npy s=$O/$w/v-s.npy; done
python cross.py tell c=$O/cross/v-c.npy e=$O/cross/v-e.npy s=$O/cross/v-s.npy
python full.py scarab "s=R3(G,s=.5,allow=.25,h=.8)"; bash tell.sh scarab s
