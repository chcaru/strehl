# judge.sh <program>: the engine's folds, put where the pit lane's and the reviewer's scripts (copied, only their folder's name changed) look for a picture.
# out/my-rule.npy = the engine's today, v-Q3 / m-Q3 = the engine's form, v-placebo. The picks of sharp planes (blocks, ev) are those scripts' own, made from the planes.
cd /g/strehl-work/qf-pitfit/judge/py && . ./env.sh && python - $1 <<'P'
import sys, numpy as np; sys.path.insert(0,'C:/strehl-scratch/impl/wt/qf-pitfit/experiments/quality-fixes-2026-12-18/qf-pitfit')
import pic
for w in ('beetle','scarab','dragonfly','planted','glinthair'):
    o=pic.G/'judge/run'/w/'out'; o.mkdir(parents=True,exist_ok=True)
    for arm,name in (('today','my-rule'),('pits','v-Q3'),('placebo','v-placebo'),('pits64','v-64')):
        if (pic.G/f'folds/{sys.argv[1]}-{w}-{arm}/fold.json').exists():
            np.save(o/f'{name}.npy',pic.fold(f'{sys.argv[1]}-{w}-{arm}'))
            if arm!='today': np.save(o/f'{name.replace("v-","m-")}.npy',pic.mask(f'{sys.argv[1]}-{w}-{arm}'))
            print(w,arm)
P
