"""The fold's response to one plane's level, split into a uniform share and a local kernel (delta plant).

  python kernel2.py <out json> <render dir A> <render dir B (delta plant)> <mkgains json> [--far 7]

ratio - 1 at a cell = plant x [ u + K(d - k) ] summed over the planted planes k, with u the share of every
plane in every cell's level (a plain mean over N planes has u = 1 / N) and K the local part around the
plane's own depth. u is read on cells further than FAR planes from every planted plane; K by bins of
0.25 plane within +-FAR/2... of the nearest planted plane after removing the floor. Reported: u N (the
uniform fraction of the level), the local kernel's peak, FWHM and integral (the local fraction), by tone
class (cells of low, mid and high local texture), and the cell-to-cell step of the ratio (sharpness of
the footprint).
"""
import json, pathlib, re, sys
import numpy as np, tifffile
out, A, B, fj = sys.argv[1:5]
far = 7.0
A, B = pathlib.Path(A), pathlib.Path(B)
with tifffile.TiffFile(A / 'result.depth.tif') as t:
    depth, contrast = t.pages[0].asarray(), t.pages[1].asarray()
meta = json.load(open(A / 'result.depth.json'))
frames = [f.split('.')[0] for f in meta['frames']]
N = len(frames)
j = json.load(open(fj))
fac = {f.split('.')[0]: c for f, c in zip(j['files'], j['factor'])}
q = np.array([1.0 / fac.get(f, 1.0) for f in frames])
hit = np.nonzero(np.abs(q - 1) > 1e-6)[0]
plant = float(q[hit[0]] - 1)
cover = float(re.search(r'field of view scaled to ([0-9.]+)', (A / 'log.txt').read_text(encoding='utf-8', errors='replace')).group(1))
ny, nx = depth.shape
jj = np.clip(np.round((ny - 1) / 2 + (np.arange(ny) - (ny - 1) / 2) * cover).astype(int), 0, ny - 1)
ii = np.clip(np.round((nx - 1) / 2 + (np.arange(nx) - (nx - 1) / 2) * cover).astype(int), 0, nx - 1)
depth, contrast = depth[np.ix_(jj, ii)], contrast[np.ix_(jj, ii)]
def cells(p):
    g = tifffile.memmap(p / 'master.tiff')[..., 1]
    return np.array(g[:ny * 16, :nx * 16]).reshape(ny, 16, nx, 16)
ca, cb = cells(A), cells(B)
ga, gb = ca.mean((1, 3)), cb.mean((1, 3))
tex = ca.std((1, 3)) / np.maximum(ga, 1e-9)          # local texture of the default master, per cell
lit = (ga > 0.02 * np.percentile(ga, 99.5)) & (contrast > 0)
v = np.where(lit, gb / np.where(lit, ga, 1) - 1, np.nan)
near = np.min([np.abs(depth - k) for k in hit], 0)
which = np.argmin([np.abs(depth - k) for k in hit], 0)
dz = depth - hit[which]
res = {'planes': N, 'planted': hit.tolist(), 'plant': plant}
t1, t2 = np.percentile(tex[lit], [33, 67])
classes = {'all': lit, 'smooth third': lit & (tex <= t1), 'middle third': lit & (tex > t1) & (tex <= t2), 'textured third': lit & (tex > t2)}
bins = np.arange(-far, far + 1e-6, 0.5); cen = 0.5 * (bins[1:] + bins[:-1])
for name, sel in classes.items():
    f = sel & (near > far)
    floor = float(np.nanmedian(v[f]))
    u = floor / (plant * len(hit))
    K = []
    for lo, hi in zip(bins[:-1], bins[1:]):
        s = sel & (dz >= lo) & (dz < hi) & (near <= far)
        K.append((float(np.nanmean(v[s])) - floor) / plant if s.sum() > 30 else float('nan'))
    K = np.array(K)
    peak = float(np.nanmax(K)); integ = float(np.nansum(np.where(np.abs(cen) <= 5, K, 0)) * 0.5)
    half = np.nonzero(K > 0.5 * peak)[0]
    fwhm = float((half.max() - half.min() + 1) * 0.5) if len(half) else float('nan')
    res[name] = {'cells': int(sel.sum()), 'far_cells': int(f.sum()), 'uniform_share_per_plane': u, 'uniform_fraction': u * N,
                 'local_peak': peak, 'local_fwhm_planes': fwhm, 'local_fraction': integ, 'centres': cen.tolist(), 'K_local': K.tolist(),
                 'own_depth_total': peak + u}
    print('%-15s cells %6d | uniform share %.4f per plane = %.2f of the level (plain mean: %.4f) | local kernel peak %.3f FWHM %.1f planes integral %.2f | a plane\'s own depth carries %.3f of its level'
          % (name, sel.sum(), u, u * N, 1.0 / N, peak, fwhm, integ, peak + u))
    if name == 'all':
        print('   K_local(dz):', ' '.join('%+.1f:%.3f' % (c, k) for c, k in zip(cen, K) if abs(c) <= 5))
x = v[lit]
res['ratio'] = {'p50': float(np.percentile(x, 50)), 'p99': float(np.percentile(x, 99)), 'p999': float(np.percentile(x, 99.9)), 'max': float(x.max()), 'min': float(x.min()),
                'share_over_1pct': float(np.mean(np.abs(x - np.median(x)) > 0.01)), 'share_over_2pct': float(np.mean(np.abs(x - np.median(x)) > 0.02))}
print('ratio - 1 over lit cells: median %+.4f p99 %+.4f p99.9 %+.4f max %+.4f min %+.4f | cells more than 1 %% from the median: %.2f %%, more than 2 %%: %.2f %%'
      % (res['ratio']['p50'], res['ratio']['p99'], res['ratio']['p999'], res['ratio']['max'], res['ratio']['min'], 100 * res['ratio']['share_over_1pct'], 100 * res['ratio']['share_over_2pct']))
json.dump(res, open(out, 'w'))
