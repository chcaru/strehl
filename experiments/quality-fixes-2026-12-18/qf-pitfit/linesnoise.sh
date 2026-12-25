# linesnoise.sh <program's tag> <window> <planes> | <tag> made: the reviewer's lines on the hidden check `engine-noise`, beside the form (v-Q3, as judge.sh put it there).
# Line 6 has the noise of the form itself, at the place where this mask acts. The scripts are the reviewer's and the pit lane's; line6.py and twelve.py are read with another arm's name. One job of hold.py's.
TAG=$1; shift; cd /g/strehl-work/qf-pitfit/judge/py && . ./env.sh
python - $TAG $1 <<'P'
import sys, numpy as np; sys.path.insert(0,'C:/strehl-scratch/impl/wt/qf-pitfit/experiments/quality-fixes-2026-12-18/qf-pitfit')
import pic
for w in (('planted','glinthair') if sys.argv[2]=='made' else (sys.argv[2],)):
    o=pic.G/'judge/run'/w/'out'; a=f'{sys.argv[1]}-{w}-noise'
    np.save(o/'v-noise.npy',pic.fold(a)); np.save(o/'m-noise.npy',pic.mask(a))
P
if [ $1 = made ]; then WIN=planted NP=131 python hairs9.py v-Q3 v-noise; WIN=glinthair NP=182 python glinthair.py v-Q3 v-noise; exit; fi
export WIN=$1 NP=$2
bash lines4.sh $1 $2 v-Q3 v-noise
if [ $1 != dragonfly ]; then
  sed "s/'Q3':'m-Q3'/'Q3':'m-Q3','noise':'m-noise'/; s/N=grain(n)/N=grain('Q3')/" rev/line6.py > rev/line6noise.py; python rev/line6noise.py Q3 noise
  python -c "import hairs; hairs.tell(('v-Q3','v-noise'))"
fi
[ $1 = scarab ] && sed "s/'v-placebo'/'v-noise'/" twelve.py > twelvenoise.py && python twelvenoise.py
exit 0
