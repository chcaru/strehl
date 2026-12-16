"""Compare stale.py's in-desktop previews with fresh offline renders of the same recipes.

  python stale_cmp.py <work> <tag>
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

work, tag = Path(sys.argv[1]), sys.argv[2]
DUMP = r'C:\strehl-scratch\impl\review-relief\bin\review-relief-dump.exe'
MASTER = rf'C:\strehl-scratch\impl\relief\photos\{tag}\master.tiff'
rep = json.loads((work / 'report.json').read_text())
u0, v0, u1, v1 = rep['box']
W, H = 9504, 6336
x0, y0 = int(np.floor(np.float32(u0) * np.float32(W))), int(np.floor(np.float32(v0) * np.float32(H)))
x1, y1 = int(np.ceil(np.float32(u1) * np.float32(W))), int(np.ceil(np.float32(v1) * np.float32(H)))
out = {}
for e in rep['log']:
    if not e.get('preview'):
        continue
    name = e['name']
    d = work / f'off-{name}'
    d.mkdir(exist_ok=True)
    import os
    env = dict(os.environ, REVIEW_REGION=f'{x0},{y0},{x1},{y1}')
    r = subprocess.run([DUMP, MASTER, str(work / f'{name}-recipe.json'), str(d), 'view', str(e['relief'])],
                       capture_output=True, text=True, env=env)
    off = np.fromfile(d / f"view-native-{float(e['relief']):.2f}.u8", np.uint8).reshape(y1 - y0, x1 - x0, 3)
    pre = np.asarray(Image.open(e['preview']).convert('RGB'))
    if pre.shape != off.shape:
        out[name] = {'shape': [list(pre.shape), list(off.shape)], 'exit': r.returncode}
        continue
    diff = np.abs(pre.astype(int) - off.astype(int)).max(-1)
    out[name] = {'max': int(diff.max()), 'over1': int((diff > 1).sum()), 'mean': round(float(diff.mean()), 3),
                 'exit': r.returncode}
    print(name, out[name], flush=True)
(work / 'compare.json').write_text(json.dumps(out, indent=1))
