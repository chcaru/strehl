"""Lane relief, round 3: stale3.py's in-desktop previews against fresh offline renders of the same recipes
on the master each showed (`relief-dump view`, a new process, no cache shared). A stale field shows as a
difference over 0 codes. The controls: each edit changed the preview it follows.

  python stale3_cmp.py <work>
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

work = Path(sys.argv[1])
DUMP = r'C:\strehl-scratch\impl\relief\r3\bin\relief-dump.exe'
rep = json.loads((work / 'report.json').read_text())
W, H = 9504, 6336
out = {}
prev = {}
for e in rep['log']:
    if 'previews' not in e:
        continue
    for region, p in e['previews'].items():
        if 'png' not in p:
            out[f"{e['name']}/{region}"] = p
            continue
        u0, v0, u1, v1 = p['box']
        x0, y0 = int(np.floor(np.float32(u0) * np.float32(W))), int(np.floor(np.float32(v0) * np.float32(H)))
        x1, y1 = int(np.ceil(np.float32(u1) * np.float32(W))), int(np.ceil(np.float32(v1) * np.float32(H)))
        d = work / f"off-{e['name']}-{region}"
        d.mkdir(exist_ok=True)
        env = dict(os.environ, REVIEW_REGION=f'{x0},{y0},{x1},{y1}')
        r = subprocess.run([DUMP, e['master'], str(work / f"{e['name']}-recipe.json"), str(d), 'view',
                            str(e['relief'])], capture_output=True, text=True, env=env)
        off = np.fromfile(d / f"view-native-{float(e['relief']):.2f}.u8", np.uint8).reshape(y1 - y0, x1 - x0, 3)
        pre = np.asarray(Image.open(p['png']).convert('RGB'))
        res = {'exit': r.returncode, 'relief': e['relief'], 'spots': e['spots'], 'master_sha': e['master_sha'][:16]}
        if pre.shape != off.shape:
            res['shape'] = [list(pre.shape), list(off.shape)]
        else:
            diff = np.abs(pre.astype(int) - off.astype(int)).max(-1)
            res.update({'max_codes': int(diff.max()), 'pixels_differing': int((diff > 0).sum())})
            key = (e['tag'], region)
            if key in prev:
                ch = np.abs(pre.astype(int) - prev[key][1].astype(int)).max(-1)
                res['changed_from'] = prev[key][0]
                res['pixels_changed_by_the_step'] = int((ch > 0).sum())
            prev[key] = (e['name'], pre)
        out[f"{e['name']}/{region}"] = res
        print(e['name'], region, json.dumps(res), flush=True)
(work / 'compare.json').write_text(json.dumps(out, indent=1))
