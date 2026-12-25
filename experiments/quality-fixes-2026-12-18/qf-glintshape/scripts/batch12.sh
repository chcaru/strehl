. ./env.sh; O=/g/strehl-work/qf-glintshape; R3=$(cygpath -w $PWD/../../qf-pitdiscs/round-3/scripts); while ! grep -q "noise told" $O/log/b11.txt; do sleep 5; done
for w in scarab beetle; do BASE=r4 python full.py $w "with4=U(G)"; bash tell.sh $w with4 | grep -v "^("; python linei.py $w with4 2>/dev/null;  python lines.py $w with4; echo "=== $w with4 told"; done
