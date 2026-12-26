. ./env.sh; O=/g/strehl-work/qf-glintshape
python full.py eighteen "d=T4(G,least=2,reach=16,far=1)" "e=T4(G,least=1,reach=16,h2=.1,far=1,ramp=(.3,.6))"
python hairtell.py eighteen d=$O/eighteen/v-d.npy e=$O/eighteen/v-e.npy
python full.py scarab  "d=T4(G,least=2,reach=16,far=1)" "e=T4(G,least=1,reach=16,h2=.1,far=1,ramp=(.3,.6))"; bash tell.sh scarab d e | grep -v "^("; python linei.py scarab d e 2>/dev/null; python thinkept.py scarab d e
