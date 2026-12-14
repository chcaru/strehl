"""Review of lane screen-rest, D4 (Relief): a proxy at the specification's stage.

The specification (finish.md, D4) runs the local Laplacian on the master's log2 luminance, about the subject's
matte-weighted median level, and the preview multiplies the master by the resulting gain before the finish.
Here: the research round's llf.py (sigma 1 stop, alpha 1, beta 0.6), on the master's luminance (the placement's
norm: luma floored at 0.0722 x the largest channel) over a window of the crop plus 600 px; the matte is what
today's developed picture shows above black (display-linear luminance over 1e-3, the lane's threshold); the pivot is
the median of the master's log2 luminance over that matte in the whole picture (every 8th pixel). The gain multiplies the master's three channels in the window; the modified master is written to scratch
and developed by candidate 10's CLI with the owner's own recipe. Labelled DERIVED (outside the engine).

  python d4spec.py <tag> <x> <y> <s> [beta]
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import tifffile

SCR = pathlib.Path('C:/strehl-scratch/impl/review-screen')
LIB = pathlib.Path('C:/Users/chris/Pictures/Strehl')
PICS = {'scarab': 'strehl-1796501579584-8236-0', 'moth': 'strehl-1796662060204-26336-0',
        'harl': 'strehl-1795373067952-16708-0', 'striped': 'strehl-1796517716087-30520-0'}
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/review-screen/experiments/frontier-2026-12-10/rendering')
import llf  # noqa: E402

tag = sys.argv[1]
x, y, s = map(int, sys.argv[2:5])
beta = float(sys.argv[5]) if len(sys.argv) > 5 else 0.6
match = len(sys.argv) > 6 and sys.argv[6] == 'match'   # one exposure gain so the window's median subject level is kept
src = LIB / PICS[tag] / 'master.tiff'
with tifffile.TiffFile(str(src)) as t:
    desc = t.pages[0].description
    m = t.pages[0].asarray()
base = json.loads(desc.split('DisplayBaseline: ', 1)[1].split('\n')[0])
blk, wht = base['black'], base['white']
W8 = np.array([0.2126, 0.7152, 0.0722], np.float32)


def norm(v):
    return np.maximum(v @ W8, 0.0722 * v.max(-1))


def placed(n):
    return (n - blk) / (wht - blk)


sub = m[::8, ::8]
ns = norm(sub)
# the matte: what today's developed picture shows above black (display-linear luminance over 1e-3)
dv = tifffile.memmap(str(SCR / 'dev' / tag / 'full.tiff'))[::8, ::8].astype(np.float64) / 65535.0
dv = np.where(dv <= 0.04045, dv / 12.92, ((dv + 0.055) / 1.055) ** 2.4) @ np.array([0.2126, 0.7152, 0.0722])
ms = (dv > 1e-3) & (ns > 0)
matte_full = None
pivot = float(np.median(np.log2(np.maximum(ns[ms], 1e-9))))

pad = 600
H, W, _ = m.shape
x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(W, x + s + pad), min(H, y + s + pad)
win = m[y0:y1, x0:x1].astype(np.float64)
n = norm(win)
dw = tifffile.memmap(str(SCR / 'dev' / tag / 'full.tiff'))[y0:y1, x0:x1].astype(np.float64) / 65535.0
dw = np.where(dw <= 0.04045, dw / 12.92, ((dw + 0.055) / 1.055) ** 2.4) @ np.array([0.2126, 0.7152, 0.0722])
mask = (dw > 1e-3) & (n > 0)
del dw
l = np.log2(np.maximum(n, 1e-9)).astype(np.float32)
out = llf.llf(l, sigma=1.0, alpha=1.0, beta=beta, pivot=pivot, mask=mask)
gain = np.where(mask, 2.0 ** (out - l), 1.0)
if match:
    gain = np.where(mask, gain / 2.0 ** float(np.median(np.log2(gain[mask]))), 1.0)
    beta_tag = f'{beta}m'
else:
    beta_tag = f'{beta}'
m2 = m.copy()
m2[y0:y1, x0:x1] = (win * gain[..., None]).astype(np.float32)
work = SCR / 'd4' / tag
work.mkdir(parents=True, exist_ok=True)
mp = work / f'master-relief{beta_tag}.tiff'
tifffile.imwrite(str(mp), m2, photometric='rgb', description=desc, metadata=None, rowsperstrip=1)
del m2
outp = work / f'full-relief{beta_tag}.tiff'
cmd = [str(SCR / 'bin' / 'strehl-cli.exe'), 'develop', '--recipe', str(SCR / 'dev' / tag / 'recipe.json'),
       '--out', str(outp), str(mp)]
r = subprocess.run(cmd, capture_output=True, text=True)
print('develop exit', r.returncode, r.stderr[-500:])
mp.unlink()
if r.returncode != 0:
    sys.exit(r.returncode)
today = np.array(tifffile.memmap(str(SCR / 'dev' / tag / 'full.tiff'))[y:y + s, x:x + s])
_mm = tifffile.memmap(str(outp))
rel = np.array(_mm[y:y + s, x:x + s])
del _mm
cy, cx = y - y0, x - x0
g = gain[cy:cy + s, cx:cx + s]
gm = mask[cy:cy + s, cx:cx + s]
print(json.dumps({'tag': tag, 'x': x, 'y': y, 's': s, 'beta': beta, 'matched_exposure': match, 'pivot_log2': pivot,
                  'gain_stops_p5_p50_p95_subject': [float(np.percentile(np.log2(g[gm]), q)) for q in (5, 50, 95)],
                  'ground_px': int((~gm).sum()),
                  'ground_changed_px': int((np.asarray(rel)[~gm] != np.asarray(today)[~gm]).any(-1).sum())}))
np.save(work / f'crop-x{x}-y{y}-s{s}-relief{beta_tag}.npy', np.asarray(rel))
outp.unlink()
