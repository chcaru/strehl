"""Review of qh-compute-02 (reviewer's own estimator, not the lane's tiles or classes).

    python -I level_review.py <restored master> <unrestored master> <out.json>

Per 128 px tile of the whole frame, per channel, from the two linear masters only:
- mean (the tile's total light / area), median, and the ratio of each restored over unrestored;
- the square-root-domain mean E[sqrt(x + o)] of each (a unit-DC filter in that domain keeps it);
- the identity mean(x) + o = E[r]^2 + Var(r), r = sqrt(x + o), split the level change into the part from
  E[r] moving and the part from Var(r) growing (energy added by sharpening in the root domain);
- the strength of the restoration on the tile: rms of (restored - unrestored) high-passed, over the mean.
Tiles are classed by that strength (where the restoration acted), not by the lane's detail S/N classes.
Totals: the whole frame's light per channel, and the light in the union of acting tiles grown by 2 tiles
(if light were only moved between tiles, the grown region's total would stay put).
o = 25 DN / 14848 in master units for every channel (the lane's stand-in for the engine's norm.scale).
"""
import json
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter, binary_dilation

rp, up, outp = sys.argv[1:4]
A = tifffile.memmap(rp)
B = tifffile.memmap(up)
H, W, _ = A.shape
T = 128
OFF = 25.0 / 14848.0
ny, nx = H // T, W // T
keys = ['mean_a', 'mean_b', 'med_a', 'med_b', 'rmean_a', 'rmean_b', 'rvar_a', 'rvar_b', 'act']
st = {k: np.zeros((ny, nx, 3)) for k in keys}
tot_a = np.zeros(3)
tot_b = np.zeros(3)
for i in range(ny):
    a = np.asarray(A[i * T:(i + 1) * T, :nx * T, :3], np.float64)
    b = np.asarray(B[i * T:(i + 1) * T, :nx * T, :3], np.float64)
    tot_a += a.sum((0, 1))
    tot_b += b.sum((0, 1))
    d = a - b
    for c in range(3):
        dh = d[:, :, c] - gaussian_filter(d[:, :, c], 4.0)
        ra = np.sqrt(np.maximum(a[:, :, c], 0) + OFF)
        rb = np.sqrt(np.maximum(b[:, :, c], 0) + OFF)
        for j in range(nx):
            s = slice(j * T, (j + 1) * T)
            ta, tb = a[:, s, c], b[:, s, c]
            st['mean_a'][i, j, c] = ta.mean()
            st['mean_b'][i, j, c] = tb.mean()
            st['med_a'][i, j, c] = np.median(ta)
            st['med_b'][i, j, c] = np.median(tb)
            st['rmean_a'][i, j, c] = ra[:, s].mean()
            st['rmean_b'][i, j, c] = rb[:, s].mean()
            st['rvar_a'][i, j, c] = ra[:, s].var()
            st['rvar_b'][i, j, c] = rb[:, s].var()
            st['act'][i, j, c] = np.sqrt((dh[:, s] ** 2).mean()) / max(tb.mean(), 1e-6)
    print('row', i, 'of', ny, flush=True)

mb = st['mean_b']
lvl_ok = mb[:, :, 1] > 20 * OFF  # tiles well above the root offset (not ground)
actg = st['act'][:, :, 1]
res = {'tile': T, 'off': OFF, 'frame_total_ratio': (tot_a / tot_b).tolist(), 'classes': {}}
edges = [0, 0.002, 0.01, 0.03, 0.06, 1e9]
for lo, hi in zip(edges[:-1], edges[1:]):
    m = lvl_ok & (actg >= lo) & (actg < hi)
    n = int(m.sum())
    if n == 0:
        continue
    r_mean = st['mean_a'][m] / st['mean_b'][m]
    r_med = st['med_a'][m] / st['med_b'][m]
    r_root = st['rmean_a'][m] / st['rmean_b'][m]
    # identity split, per tile, in units of the unrestored tile mean
    d_tot = (st['mean_a'][m] - st['mean_b'][m]) / st['mean_b'][m]
    d_var = (st['rvar_a'][m] - st['rvar_b'][m]) / st['mean_b'][m]
    d_rm = (st['rmean_a'][m] ** 2 - st['rmean_b'][m] ** 2) / st['mean_b'][m]
    gr_a = st['mean_a'][m][:, 1] / st['mean_a'][m][:, 0]
    gr_b = st['mean_b'][m][:, 1] / st['mean_b'][m][:, 0]
    res['classes']['act %.3f-%.3f' % (lo, hi)] = {
        'n': n,
        'mean_ratio_median': np.median(r_mean, 0).tolist(),
        'mean_ratio_p10': np.percentile(r_mean, 10, 0).tolist(),
        'mean_ratio_p90': np.percentile(r_mean, 90, 0).tolist(),
        'median_ratio_median': np.median(r_med, 0).tolist(),
        'root_mean_ratio_median': np.median(r_root, 0).tolist(),
        'split_total_median': np.median(d_tot, 0).tolist(),
        'split_var_part_median': np.median(d_var, 0).tolist(),
        'split_rootmean_part_median': np.median(d_rm, 0).tolist(),
        'G_over_R_change_median': float(np.median(gr_a / gr_b)),
    }
    print('act', lo, hi, n, 'mean', np.round(np.median(r_mean, 0), 4), 'median', np.round(np.median(r_med, 0), 4),
          'root-mean', np.round(np.median(r_root, 0), 5), 'split tot/var/rootmean G',
          np.round([np.median(d_tot[:, 1]), np.median(d_var[:, 1]), np.median(d_rm[:, 1])], 4),
          'G/R', round(float(np.median(gr_a / gr_b)), 4))
acting = lvl_ok & (actg >= 0.03)
grown = binary_dilation(acting, iterations=2)
reg_a = (st['mean_a'][grown]).sum(0)
reg_b = (st['mean_b'][grown]).sum(0)
ring = grown & ~acting
res['acting_tiles'] = int(acting.sum())
res['grown_region_total_ratio'] = (reg_a / reg_b).tolist()
res['ring_only_total_ratio'] = (st['mean_a'][ring].sum(0) / st['mean_b'][ring].sum(0)).tolist()
res['acting_only_total_ratio'] = (st['mean_a'][acting].sum(0) / st['mean_b'][acting].sum(0)).tolist()
print('frame total ratio', np.round(tot_a / tot_b, 5), 'acting', res['acting_only_total_ratio'],
      'grown', res['grown_region_total_ratio'], 'ring', res['ring_only_total_ratio'])
np.savez_compressed(outp.replace('.json', '-tiles.npz'), **st)
json.dump(res, open(outp, 'w'), indent=1)
