"""Candidate 15, check 4: relief15.py's previews against the exports and fresh offline renders.

- The 100 % view against the export: each preview (8-bit) against the same region of the full-size 16-bit sRGB
  TIFF exported in the same state, rounded to 8 bits ((v + 128) // 257, the lane's transform). Relief off first
  (the method's control), then 1.00. A planted one-code change must be counted.
- The ground at full size: pixels at code 0 in the off export (8 bits, every channel; and 16 bits) that the 1.00
  export lights. A planted +1 patch on that ground must be counted in full.
- Undo and redo: the preview after undo equals the one before Relief; after redo, the one at 1.00.
- A look edit after it: the preview against a fresh offline render (`relief-dump view`, built from the merged
  tree, a new process) of the recipe the editor held, at the Relief it held.

  python -I relief15_cmp.py <work> <relief-dump.exe>
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

work, dump = Path(sys.argv[1]), sys.argv[2]
rep = json.loads((work / 'report.json').read_text(encoding='utf-8'))
cap = {e['name']: e for e in rep['log'] if 'preview' in e or 'preview_error' in e}
exp = {e['name']: e['export'] for e in rep['log'] if 'export' in e}
out = {}


def to8(a16):
    return ((a16.astype(np.uint32) + 128) // 257).astype(np.uint8)


def png(name):
    return np.asarray(Image.open(cap[name]['preview']).convert('RGB'))


def diff(a, b):
    if a.shape != b.shape:
        return {'shape': [list(a.shape), list(b.shape)]}
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(-1)
    return {'max_codes': int(d.max()), 'pixels_differing': int((d > 0).sum()), 'pixels': int(d.size)}


full = {k: tifffile.imread(v) for k, v in exp.items()}
for k, a in full.items():
    out[f'export {k}'] = {'shape': list(a.shape), 'dtype': str(a.dtype)}
x0, y0, x1, y1 = cap['e0-scarab-off']['pix']
for state, export in (('e0-scarab-off', 'e0-scarab-off-export'), ('e1-scarab-relief1.00', 'e1-scarab-relief100-export')):
    view = png(state)
    crop = to8(full[export][y0:y1, x0:x1, :3])
    r = diff(view, crop)
    planted = view.copy()
    planted[7, 7, 0] ^= 1
    r['control_planted_counted'] = diff(planted, crop)['pixels_differing'] - r.get('pixels_differing', 0)
    out[f'100 % view against export, {state}'] = r
out['Relief changes the preview (e1 against e0)'] = diff(png('e1-scarab-relief1.00'), png('e0-scarab-off'))
out['undo returns the picture (e2 against e0)'] = diff(png('e2-scarab-undo'), png('e0-scarab-off'))
out['redo (e3 against e1)'] = diff(png('e3-scarab-redo'), png('e1-scarab-relief1.00'))

# The ground at full size.
off, on = full['e0-scarab-off-export'][..., :3], full['e1-scarab-relief100-export'][..., :3]
off8, on8 = to8(off), to8(on)
g8 = (off8 == 0).all(-1)
g16 = (off == 0).all(-1)
lit8 = g8 & (on8 > 0).any(-1)
lit16 = g16 & (on > 0).any(-1)
ys, xs = np.nonzero(g8)
pick = (ys > 50) & (ys < off.shape[0] - 100) & (xs > 50) & (xs < off.shape[1] - 100)
py, px = int(ys[pick][len(ys[pick]) // 2]), int(xs[pick][len(xs[pick]) // 2])
planted = on8.copy()
patch = g8[py:py + 50, px:px + 50]
planted[py:py + 50, px:px + 50][patch] += 1
out['ground at full size'] = {
    'code0_pixels_off_8bit': int(g8.sum()), 'lit_at_1.00_8bit': int(lit8.sum()),
    'code0_pixels_off_16bit': int(g16.sum()), 'lit_at_1.00_16bit': int(lit16.sum()),
    'control_patch_ground_pixels': int(patch.sum()),
    'control_patch_counted': int((g8 & (planted > 0).any(-1)).sum()) - int(lit8.sum()),
    'pixels_changed_anywhere_8bit': int((off8 != on8).any(-1).sum())}
del off, on, off8, on8, full

# A look edit after it: the preview against a fresh offline render.
for name in ('e3-scarab-redo', 'e4-scarab-look-edit', 'e5-weevil-relief1.00-look-edit'):
    e = cap[name]
    x0, y0, x1, y1 = e['pix']
    d = work / f'off-{name}'
    d.mkdir(exist_ok=True)
    env = dict(os.environ, REVIEW_REGION=f'{x0},{y0},{x1},{y1}')
    env.pop('RELIEF_EVIDENCE_HOLD_FROM', None)
    r = subprocess.run([dump, e['master'], str(work / f'{name}-recipe.json'), str(d), 'view', str(e['relief'])],
                       capture_output=True, text=True, env=env)
    res = {'exit': r.returncode, 'relief': e['relief'], 'stderr': r.stderr[-300:]}
    f = d / f"view-native-{float(e['relief']):.2f}.u8"
    if f.exists():
        offline = np.fromfile(f, np.uint8).reshape(y1 - y0, x1 - x0, 3)
        res.update(diff(png(name), offline))
    out[f'preview against a fresh offline render, {name}'] = res
out['look edit changed the preview (e4 against e3)'] = diff(png('e4-scarab-look-edit'), png('e3-scarab-redo'))
for k, v in out.items():
    print(k, json.dumps(v), flush=True)
(work / 'compare.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
