"""Review: each fuzz variant alone in headless Edge 159 (one page each, 400 x 300 window, the image scaled to fit).
Records whether a screenshot was written and the mean code of the image area (grey page background 90)."""
import json
import pathlib
import subprocess

import numpy as np
from PIL import Image

S = pathlib.Path('C:/strehl-scratch/impl/review-d6b')
F = S / 'fuzz'
res = {}
names = sorted(p.stem for p in F.glob('*.avif'))
names = ['original'] + names
for n in names:
    src = (S / 'web' / 'scarab' / 'web-gm.avif') if n == 'original' else F / f'{n}.avif'
    page = F / f'{n}.html'
    page.write_text(f'<!doctype html><html><body style="margin:0;background:rgb(90,90,90)">'
                    f'<img src="{src.as_uri()}" style="width:400px;height:267px;display:block"></body></html>')
    png = S / 'shots' / f'fuzz-{n}.png'
    subprocess.run(['python', str(S / 'scripts' / 'edgeshot.py'), str(page), '400', '300', str(png)], capture_output=True)
    if png.exists():
        a = np.asarray(Image.open(png).convert('RGB')).astype(float)[:267]
        res[n] = {'shot': True, 'mean_code': round(float(a.mean()), 1), 'share_grey90': round(float((np.abs(a - 90).max(-1) < 2).mean()), 3)}
    else:
        res[n] = {'shot': False}
    print(n, res[n], flush=True)
(S / 'results').mkdir(exist_ok=True)
(S / 'results' / 'fuzz-edge.json').write_text(json.dumps(res, indent=1))
