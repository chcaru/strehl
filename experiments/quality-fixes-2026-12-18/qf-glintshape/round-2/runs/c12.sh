. ./env.sh; O=/g/strehl-work/qf-glintshape; FORM="T4(G,least=2,far=1,reach=16,a=.1,broad=1.2,inplane=(.1,.3),rival=(1.5,2.5))"
R3=$(cygpath -w $PWD/../../qf-pitdiscs/round-3/scripts); while ! grep -q "all told" $O/log/c13.txt; do sleep 5; done
for w in scarab beetle dragonfly; do echo "=== $w"
python linei.py $w p4 P 2>/dev/null | grep "acts\|the window" | cut -c1-420
[ $w = dragonfly ] || python thinkept.py $w p4 P T R PL
python lines.py $w p4 P PL T R 2>&1 | cut -c1-420; PYTHONPATH="$PYTHONPATH;$R3" python lines2.py $w p4 P PL 2>&1 | grep -v "plane .* alone" | cut -c1-260
python noise2.py $w "P=$FORM"; done
python lined2.py scarab P; python lined2.py beetle P; echo all told
