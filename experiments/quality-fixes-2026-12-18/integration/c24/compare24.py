"""Candidate 24, check d: what the render with both switches changes against each switch alone.

    python -B compare24.py <hot run> <specks run> <both run> <unset run> <crop folder>

Runs are folders with master.tiff (linear, 1 is white) and render.log. A place is an 8-connected patch of pixels that
differ by more than 0.0001 of white in any channel. Paths: where the alignment draws a mapped hot site in the picture
(qf-hotsites/scripts/paths.py), at the render's own cover (result.depth.json). Crops: unset, hot sites, specks, both, left to right, 200 px, unresampled,
one transform (linear x gain, sRGB curve, clipped)."""
import json
import pathlib
import re
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path('C:/strehl-scratch/impl/wt/qf-c24/experiments/quality-fixes-2026-12-18/qf-hotsites/scripts')))
import paths                                                                                 # noqa: E402

HOT, SPECK, BOTH, UNSET, CROPS = (pathlib.Path(p) for p in sys.argv[1:6])
CROPS.mkdir(parents=True, exist_ok=True)
read = lambda r: tifffile.imread(r / 'master.tiff').astype(np.float32)                       # noqa: E731


def repairs(run):
    """The main fold's repaired sites: {(file, x, y): excess}. The preview prints its own list before the last install."""
    lines = open(run / 'render.log', encoding='utf-8', errors='replace').read().splitlines()
    at = [i for i, s in enumerate(lines) if s.startswith('site hits       : reject')]
    out, all_ = {}, {}
    for i, s in enumerate(lines):
        if s.startswith('site hits       : plane') and 'repaired' in s:
            for f, x, y, e in re.findall(r'(\S+) \((\d+), (\d+)\) \d+ -> \d+ \(\+(\d+) DN', s):
                all_[(f, int(x), int(y))] = int(e)
                if i > at[-1]:
                    out[(f, int(x), int(y))] = int(e)
    return out, all_, len(at), [s for s in lines if s.startswith('site hits') and 'planes tested' in s]


S = np.loadtxt(BOTH / 'result.tiff.hot-sites.txt', skiprows=2, ndmin=2)
mapped = {(int(a), int(b)) for a, b in S[:, :2]}
rs, rs_all, ns, ls = repairs(SPECK)
rb, rb_all, nb, lb = repairs(BOTH)
rec = dict(mapped_sites=len(mapped), installs=[ns, nb], closing_specks=ls, closing_both=lb,
           repaired_specks=len(rs), repaired_both=len(rb), same=len(rs.keys() & rb.keys()),
           only_specks={str(k): v for k, v in rs.items() if k not in rb}, only_both={str(k): v for k, v in rb.items() if k not in rs},
           on_mapped_site_specks=[str(k) for k in rs if k[1:] in mapped], on_mapped_site_both=[str(k) for k in rb if k[1:] in mapped],
           preview_too_on_mapped_both=[str(k) for k in rb_all if k[1:] in mapped])

wmap = sorted(BOTH.glob('solved-*.warpmap.txt'))[0]
P = paths.placements(wmap)
hot, speck, both, unset = read(HOT), read(SPECK), read(BOTH), read(UNSET)
H, W = both.shape[:2]
rec['cover'] = k = json.load(open(BOTH / 'result.depth.json'))['cover'].get('k', 1.0)
X, Y = paths.forward(S[:, 0], S[:, 1], P, k)
rec['map'] = wmap.name


def near(dx, dy):
    m = np.zeros((H, W), bool)
    x, y = np.rint(X + dx).astype(int).ravel(), np.rint(Y + dy).astype(int).ravel()
    ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
    m[y[ok], x[ok]] = True
    return ndi.binary_dilation(m, iterations=2)


on, off = near(0, 0), near(37, -23)
rec['shape'] = both.shape
for name, a in (('both_against_hot', hot), ('both_against_specks', speck), ('specks_against_unset', None), ('hot_against_unset', None)):
    b = both
    if a is None:
        a, b = unset, speck if name.startswith('specks') else hot
    d = np.abs(a - b).max(-1)
    lab, n = ndi.label(d > 1e-4, np.ones((3, 3)))
    idx = np.arange(1, n + 1)
    peak = ndi.maximum(d, lab, idx) if n else np.array([])
    pos = np.array(ndi.maximum_position(d, lab, idx)) if n else np.zeros((0, 2), int)
    o = np.argsort(-peak)[:10]
    rec[name] = dict(over={str(t): int((d > t).sum()) for t in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2)}, largest=float(d.max()), places=int(n),
                     over_1e4_on_paths=int((on & (d > 1e-4)).sum()), over_1e4_on_moved_paths=int((off & (d > 1e-4)).sum()),
                     path_px=int(on.sum()), rms_on_paths=float(np.sqrt((d[on] ** 2).mean())), rms_on_moved_paths=float(np.sqrt((d[off] ** 2).mean())),
                     top=[dict(x=int(pos[i][1]), y=int(pos[i][0]), change=round(float(peak[i]), 6), on_path=bool(on[tuple(pos[i])]),
                               before=[round(float(v), 5) for v in a[tuple(pos[i])]], after=[round(float(v), 5) for v in b[tuple(pos[i])]]) for i in o])


def show(a, gain):
    v = np.clip(a * gain, 0, 1)
    return (np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)


caps = []


def crop(tag, x, y, n=200):
    x0, y0 = int(np.clip(x - n // 2, 0, W - n)), int(np.clip(y - n // 2, 0, H - n))
    s = np.s_[y0:y0 + n, x0:x0 + n]
    gain = float(.5 / max(np.percentile(unset[s].max(-1), 99), .02))
    bar = np.full((n, 6, 3), 90, np.uint8)
    Image.fromarray(np.hstack([show(unset[s], gain), bar, show(hot[s], gain), bar, show(speck[s], gain), bar, show(both[s], gain)])).save(
        CROPS / ('%s-x%d-y%d-%d.png' % (tag, x0, y0, n)))
    caps.append('%s-x%d-y%d-%d.png: unset, hot sites, specks, both; linear x %.2f, sRGB curve; origin (%d, %d), %d px each' % (tag, x0, y0, n, gain, x0, y0, n))


t = rec['both_against_hot']['top']
if t:
    crop('speck', t[0]['x'], t[0]['y'])
t = rec['both_against_specks']['top']
if t:
    crop('hot-site', t[0]['x'], t[0]['y'])
# A speck and a hot path close together, if there is one; else the second largest speck.
dist = ndi.distance_transform_edt(~on)
t = rec['both_against_hot']['top'][1:]
if t:
    k = min(t, key=lambda p: dist[p['y'], p['x']])
    crop('speck-by-hot-path', k['x'], k['y'])
    rec['third_place_distance_to_a_path_px'] = float(dist[k['y'], k['x']])
(CROPS / 'captions.txt').write_text('\n'.join(caps) + '\n', encoding='utf-8')
json.dump(rec, open(CROPS.parent / 'compare-d.json', 'w', newline='\n'), indent=1)
print(json.dumps(rec, indent=1))
