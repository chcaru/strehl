. ./env.sh; O=/g/strehl-work/qf-glintshape; while ! grep -q "e worst" $O/log/b8.txt; do sleep 3; done
python full.py eighteen "f=T4(G,least=1,reach=16,h2=.1,far=1,agree=(.12,.3))" "h=T4(G,least=2,reach=16,h2=.1,far=1,agree=(.2,.4))"
python hairtell.py eighteen f=$O/eighteen/v-f.npy h=$O/eighteen/v-h.npy 
python full.py scarab  "f=T4(G,least=1,reach=16,h2=.1,far=1,agree=(.12,.3))" "h=T4(G,least=2,reach=16,h2=.1,far=1,agree=(.2,.4))"; bash tell.sh scarab f h | grep -v "^("; python linei.py scarab f h 2>/dev/null; python thinkept.py scarab f h
