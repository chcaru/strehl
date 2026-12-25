# judge4.sh <round 4's program> <round 3's>: the engine's folds, put where the pit lane's round 4 scripts and the reviewer's look for a picture (judge/r4, a copy with only its folder's name changed).
# out/my-rule.npy = the engine's today, v-r3 / m-r3 round 3, v-r4 / m-r4 the form, v-hand / m-hand with 1.8 + 0.4 v, v-p4 the placebo. n6-r4: the drawn noise of noise4.sh. After noise4.sh, which writes a my-rule of its own.
cd /g/strehl-work/qf-pitfit/judge/r4/py && . ./env.sh && python - $1 $2 <<'P'
import shutil, sys, numpy as np; sys.path.insert(0,'C:/strehl-scratch/impl/wt/qf-pitfit/experiments/quality-fixes-2026-12-18/qf-pitfit')
import pic
new,old=sys.argv[1:]
for w in ('beetle','scarab','dragonfly','planted','glinthair'):
    o=pic.G/'judge/r4/run'/w/'out'; first='p1' if w in ('planted','glinthair') else old
    for tag,arm,name in ((new,'today','my-rule'),(first,'pits','v-r3'),(new,'pits','v-r4'),(new,'hand','v-hand'),(new,'placebo','v-p4')):
        if (pic.G/f'folds/{tag}-{w}-{arm}/fold.json').exists():
            np.save(o/f'{name}.npy',pic.fold(f'{tag}-{w}-{arm}'))
            if arm!='today': np.save(o/f'{name.replace("v-","m-")}.npy',pic.mask(f'{tag}-{w}-{arm}'))
            print(w,name,tag,arm)
    if (o.parent/'n6-Q3r4.npy').exists():
        for n in ('r4','r3','hand'): shutil.copy2(o.parent/'n6-Q3r4.npy',o.parent/f'n6-{n}.npy')
P
