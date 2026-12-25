# noise4.sh <window> <planes>: line 6 needs drawn noise put through the form with every choice held; no fold of the engine takes that. So the pit lane's own round 4 scripts make it here
# (r2/py, copied, only their folder's name changed), and their picture beside it. One job of hold.py's. The large planes in between go at once: they are of this script alone.
cd /g/strehl-work/qf-pitfit/judge/r4/py && . ./env.sh; export WIN=$1 NP=$2; O=../run/$1
python runr.py | tail -1; python ownnoise.py; python q3.py noise Q | tail -1; python end.py Q 'Q3r4:{}'
for k in 0 1 2 3 4 5 6 7; do rm -f $O/out/w$k.npy $O/out/e$k.npy; done
python -c "import hashlib,numpy as np,replay as r; print('their array again:',hashlib.sha256(np.load(r.G/'out/v-Q3r4.npy').astype('<f4').tobytes()).hexdigest()[:16])"
