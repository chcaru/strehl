. ./env.sh; O=/g/strehl-work/qf-glintshape; R3=$(cygpath -w $PWD/../../qf-pitdiscs/round-3/scripts); while ! grep -q "scarab over told" $O/log/b10.txt; do sleep 5; done
python full.py dragonfly "form=U(G)";  python full.py dragonfly "far=shifted(G,U)";  python full.py dragonfly "one=one32(G)"
bash tell.sh dragonfly form far one | grep -v "^("; python linei.py dragonfly form far one 2>/dev/null; python lines.py dragonfly form far one; PYTHONPATH="$PYTHONPATH;$R3" python lines2.py dragonfly form one; echo "=== dragonfly told"
for w in scarab beetle; do python noise.py $w "form=U(G)"; python lined2.py $w form; done; echo "=== noise told"
