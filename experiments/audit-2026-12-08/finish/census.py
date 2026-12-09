"""Defect census candidates at native crops (audit-finish-2026-12-08).

python census.py <name> <dump-dir> <master.tiff> <outdir> [depth.tif]

Every crop is the owner's develop (disp8, the desktop's 8-bit codes at 100 %), unresampled,
256 px, origin in the file name and in census.json. Detectors rank 256 px tiles; each writes
its top tiles plus one random control tile. A detector only nominates; the verdict is visual.
  zipper   2-px period energy (checker + line, on master green) over the 4-8 px band
  fringe   chroma confined to strong luma edges (edge chroma minus chroma 6 px away), disp8
  blotch   chroma energy at 4-16 px in flat, unclipped subject areas, disp8
  glint    largest master channel over white (placed), with its ring
  clip     disp8 channels at 255
  depth    depth-map discontinuity (halo / ghost / seam witnesses), when a depth map is given
  ground   brightest ground tiles (banding / lifted ground), shown also stretched x16
"""
import sys, json, pathlib
import numpy as np
import tifffile
from scipy import ndimage as ndi
import fa

name, d, master_path, out = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3], pathlib.Path(sys.argv[4])
depth_path = sys.argv[5] if len(sys.argv) > 5 else None
out.mkdir(parents=True, exist_ok=True)
meta = json.loads((d / 'meta.json').read_text())
W, H = meta['width'], meta['height']
b = meta['baseline']
disp8 = np.memmap(d / 'disp8.u8', dtype=np.uint8, mode='r').reshape(H, W, 3)
master = tifffile.memmap(master_path)
T = 256
ny, nx = H // T, W // T

def tiles(score):
    return score[:ny * T, :nx * T].reshape(ny, T, nx, T).mean(axis=(1, 3))

d8 = np.asarray(disp8, np.float32) / 255
Y8 = fa.luma(d8)
G = np.asarray(master[..., 1], np.float32)
# zipper: 2-px period energy relative to the 4-8 px band, on master green
chk = np.abs(G[:-1, :-1] - G[1:, :-1] - G[:-1, 1:] + G[1:, 1:])
lin_h = np.abs(G[:, :-2] - 2 * G[:, 1:-1] + G[:, 2:])
lin_v = np.abs(G[:-2] - 2 * G[1:-1] + G[2:])
nyq = np.zeros_like(G)
nyq[:-1, :-1] += chk; nyq[:, 1:-1] += 0.5 * lin_h; nyq[1:-1] += 0.5 * lin_v
mid = np.abs(ndi.gaussian_filter(G, 2) - ndi.gaussian_filter(G, 4))
subj = ndi.uniform_filter(Y8, 15) > 0.08
zip_score = tiles(nyq) / (tiles(mid) + 1e-6) * (tiles(subj.astype(np.float32)) > 0.5)
# fringe
C = np.abs(d8[..., 0] - d8[..., 1]) + np.abs(d8[..., 2] - d8[..., 1])
gm = ndi.gaussian_gradient_magnitude(Y8, 1.0)
edge = gm > 0.04
Cfar = ndi.uniform_filter(C, 13)
fr = np.where(edge, np.maximum(C - Cfar, 0), 0)
fringe_score = tiles(fr)
# blotch: chroma at 4-16 px where luma is flat and the subject is mid-dark
cb, cr = d8[..., 2] - Y8, d8[..., 0] - Y8
band = lambda x: ndi.gaussian_filter(x, 2) - ndi.gaussian_filter(x, 8)
ce = band(cb) ** 2 + band(cr) ** 2
flat = (ndi.gaussian_gradient_magnitude(ndi.gaussian_filter(Y8, 2), 2) < 0.01) & subj & (Y8 < 0.6)
blotch_score = tiles(np.where(flat, ce, 0)) / (tiles(flat.astype(np.float32)) + 1e-3) * (tiles(flat.astype(np.float32)) > 0.3)
# glint: placed brightness of the largest channel
mx = np.asarray(master.max(-1), np.float32)
placed_white = (mx - b['black']) / (b['white'] - b['black'])
glint_score = tiles((placed_white > 1.0).astype(np.float32))
clip = np.any(np.asarray(disp8) == 255, -1)
clip_score = tiles(clip.astype(np.float32))
groundm = (ndi.uniform_filter(Y8, 31) < 0.03)
ground_score = tiles(np.where(groundm, Y8, 0)) * (tiles(groundm.astype(np.float32)) > 0.9)
scores = {'zipper': zip_score, 'fringe': fringe_score, 'blotch': blotch_score, 'glint': glint_score,
          'clip': clip_score, 'ground': ground_score}
stats = {'clip_px': int(clip.sum()), 'clip_all3_px': int(np.all(np.asarray(disp8) == 255, -1).sum()),
         'placed_over_white_px': int((placed_white > 1.0).sum()), 'subject_frac': float(subj.mean())}
if depth_path:
    dep = tifffile.imread(depth_path).astype(np.float32)
    if dep.ndim == 3:
        dep = dep[..., 0]
    zy, zx = H / dep.shape[0], W / dep.shape[1]
    dg = ndi.gaussian_gradient_magnitude(dep, 1.0)
    dgu = ndi.zoom(dg, (zy, zx), order=0)[:H, :W]
    if dgu.shape != (H, W):
        dgu = np.pad(dgu, ((0, H - dgu.shape[0]), (0, W - dgu.shape[1])), mode='edge')
    scores['depth'] = tiles(np.where(subj, dgu, 0))
rng = np.random.default_rng(11)
rec = {'name': name, 'tile': T, 'stats': stats, 'crops': []}
for det, sc in scores.items():
    s = np.nan_to_num(sc).ravel()
    order = np.argsort(s)[::-1]
    picks, taken = [], []
    for k in order:
        ty, tx = divmod(int(k), nx)
        if s[k] <= 0 or any(abs(ty - a) <= 1 and abs(tx - c) <= 1 for a, c in taken):
            continue
        taken.append((ty, tx)); picks.append((ty, tx, float(s[k])))
        if len(picks) == 3:
            break
    cands = [(ty, tx) for ty in range(ny) for tx in range(nx) if subj[ty * T + T // 2, tx * T + T // 2]]
    if det == 'ground':
        cands = [(ty, tx) for ty in range(ny) for tx in range(nx) if groundm[ty * T + T // 2, tx * T + T // 2]]
    if cands:
        ty, tx = cands[rng.integers(len(cands))]
        picks.append((ty, tx, float(s[ty * nx + tx])))
    for i, (ty, tx, v) in enumerate(picks):
        y0, x0 = ty * T, tx * T
        tag = 'ctrl' if i == len(picks) - 1 else str(i)
        f = out / f'{name}-{det}-{tag}-x{x0}-y{y0}.png'
        crop = np.asarray(disp8[y0:y0 + T, x0:x0 + T])
        fa.png(f, crop)
        if det == 'ground':
            fa.png(out / f'{name}-{det}-{tag}-x{x0}-y{y0}-stretch16.png', np.clip(crop.astype(np.int32) * 16, 0, 255).astype(np.uint8))
        rec['crops'].append({'detector': det, 'rank': tag, 'x': x0, 'y': y0, 'score': v, 'file': f.name})
    rec[det + '_score_p50_p99_max'] = [float(np.percentile(s, 50)), float(np.percentile(s, 99)), float(s.max())]
(out / f'{name}-census.json').write_text(json.dumps(rec, indent=1))
# contact sheet per detector: 4 crops side by side, native pixels
for det in scores:
    cs = [c for c in rec['crops'] if c['detector'] == det]
    sheet = np.zeros((T, T * len(cs) + 4 * (len(cs) - 1), 3), np.uint8) + 128
    for i, c in enumerate(cs):
        sheet[:, i * (T + 4):i * (T + 4) + T] = np.asarray(disp8[c['y']:c['y'] + T, c['x']:c['x'] + T])
    fa.png(out / f'sheet-{name}-{det}.png', sheet)
print(json.dumps({k: v for k, v in rec.items() if k != 'crops'}, indent=1))
