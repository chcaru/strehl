import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# maps.py: what is kept of the chosen picture: size, number of values, share set; and does any map follow the picture's light inside itself?
import numpy as np, pathlib, json; from PIL import Image; Image.MAX_IMAGE_PIXELS = None
F = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-finish2/finishes')
for f in ('black-jewel-beetle-b-deep', 'green-scarab-a2'):
    top = np.asarray(Image.open(F/f/'chosen/outline.png')) > 0; n = int(top.sum()); print(f, 'animal', n)
    for p in [*sorted((F/f/'chosen').glob('*.png')), *sorted((F/f).glob('*.png'))]:
        a = np.asarray(Image.open(p)); u, k = np.unique(a, return_counts=True); print(' ', p.name, a.shape, a.dtype, 'values', len(u), 'set', f'{100*int((a>0).sum())/n:.2f} % of the animal', 'between 0 and the most', f'{100*int(((a>0)&(a<a.max())).sum())/n:.2f} %')
    for p in sorted((F/f/'chosen').glob('*.npz')):
        z = np.load(p); print(' ', p.name, len(z.files), 'arrays', [(k, z[k].shape, z[k].dtype) for k in z.files[:3]], 'px kept in all', sum(int(np.prod(z[k].shape[:2])) for k in z.files), f'{100*sum(int(np.prod(z[k].shape[:2])) for k in z.files)/n:.2f} %')
        if len(z.files) == 1: a = z[z.files[0]]; print('    values', len(np.unique(a)), 'range', a.min(), a.max(), 'between .05 and .95', f'{100*((a>.05)&(a<.95)).mean():.2f} %')
    t = json.load(open(F/f/'chosen/things.json', encoding='utf-8')); print('  things', {k: len(v) for k, v in t['things'].items()})

import subprocess
