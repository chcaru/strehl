"""Every place already named, drawn or judged, per window -> work/spent.json"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
import json,re,pathlib as pl,numpy as np
ME=pl.Path('G:/strehl-work/qf-glintlines'); RV=pl.Path('C:/strehl-scratch/impl/wt/qf-review-glintlines/experiments/quality-fixes-2026-12-18/reviews'); MY=pl.Path('C:/strehl-scratch/impl/wt/qf-glintlines/experiments/quality-fixes-2026-12-18/qf-glintlines'); U={n:set() for n in('dragonfly','scarab','beetle')}
for f in [f for f in (ME/'work').glob('*-*-*.json') if f.stem.split('-')[0] in ('twelve', 'left')]: U[f.stem.split('-')[1]]|={(q['x'],q['y']) for q in json.loads(f.read_text())}
for v in json.loads((RV/'qf-glintlines/scripts/s-key.json').read_text()).values(): U[v['window']].add((v['x'],v['y']))
f=RV/'qf-glintlines/scripts'; a={n:len(v) for n,v in U.items()}; box={}
for n in U: o=json.loads((ME/f'fin/{n}/origin.json').read_text()); s=np.load(ME/f'fin/{n}/today.npy',mmap_mode='r').shape; box[n]=(*o[:2],s[1],s[0])
for t in [RV/'qf-glintlines.md',RV/'qf-glintring.md',MY/'README.md',*f.glob('*.py'),*(MY/'scripts').glob('*.py'),ME/'r2.py',ME/'r3.py']:
    if t.exists():
        for x,y in re.findall(r'\b(\d{4}), ?(\d{4})\b',t.read_text(encoding='utf8')):
            for n,(X,Y,W,H) in box.items():
                if X<=int(x)<X+W and Y<=int(y)<Y+H: U[n].add((int(x),int(y)))
print('drawn',a,'with the named',{n:len(v) for n,v in U.items()}); (ME/'work/spent.json').write_text(json.dumps({n:sorted(v) for n,v in U.items()}))
