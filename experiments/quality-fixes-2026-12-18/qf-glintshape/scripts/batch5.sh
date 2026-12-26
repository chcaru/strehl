. ./env.sh; O=/g/strehl-work/qf-glintshape; while ! grep -q "u3 .*mean 0" $O/log/b3.txt; do sleep 3; done
python full.py scarab "m1=T4(G,least=2,soft=1)" "m2=T4(G,least=2,reach=16)" "m3=T4(G,least=2,reach=16,soft=1)"; bash tell.sh scarab m1 m2 m3 | grep -v "^("; python linei.py scarab m1 m2 m3
