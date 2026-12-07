# python cause.py <weight-dump prefix> <master.tiff> <out.json> [origin_x origin_y]
"""Which frame does the merge elect, band by band, at a compact glint and around it?

Reads the CPU fold's per-band selection dump (STREHL_PYRAMID_WEIGHT_DUMP: per band the frame with
the largest weight at each coefficient, its share of the total weight, and the caller's frame labels)
and the render's linear master. Glints: local maxima of the master's luminance, binned 2 x 2 onto the
fold's plane grid, at least K_CORE times the local body level (median over 16 px blocks, the largest
of each block's 3 x 3 neighbourhood) and above an absolute floor, with no brighter maximum within
6 plane px. For each glint the finest band's winner at the core is the glint's own frame (the frame
whose sharp core the render draws). Per band k, over the coefficients within a radius of 2..6 plane px
of the core (the ring where the render draws a defocused disc), the median |winner - own frame| in
frames and the share of those coefficients won by a frame more than 5 frames from it, counted only where
the winner holds at least half the weight (a selection, not an average).

Control (the instrument must be able to fail): the same statistics at textured, glint-free points
(the finest band's weight concentrated, luminance between 1 and 2 times the body level, no glint within
24 plane px). A merge whose coarse bands follow the fine band reads the same at both.
"""
import json, pathlib, sys
import numpy as np, tifffile
from scipy import ndimage

prefix, master_path, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
ox, oy = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, 0)
dims = json.loads(pathlib.Path(prefix + '-dims.json').read_text())
labels = np.array(dims['labels']) if dims['labels'] is not None else None
bands = dims['bands']
K_CORE, FLOOR = 8.0, 200.0


def load(k, suffix, dtype):
    b = bands[k]
    return np.fromfile(f'{prefix}-b{k}-{suffix}', dtype=dtype).reshape(b['h'], b['w'])


arg = [load(k, 'arg.i32', np.int32) for k in range(len(bands))]
conc = [load(k, 'conc.f32', np.float32) for k in range(len(bands))]
frame = [np.where(a >= 0, labels[np.clip(a, 0, None)] if labels is not None else a, -1) for a in arg]
h0, w0 = arg[0].shape
M = tifffile.memmap(master_path)
H, W = M.shape[:2]
print('master', M.shape, 'band 0', (h0, w0), 'origin', (ox, oy), flush=True)
lum = np.zeros((h0, w0), np.float32)
for y0 in range(0, h0, 256):
    y1 = min(h0, y0 + 256)
    blk = np.asarray(M[2 * (y0 + oy):2 * (y1 + oy), 2 * ox:2 * (ox + w0), :3], np.float32)
    l = blk @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    l = l[:2 * (y1 - y0), :2 * w0]
    lum[y0:y1, :l.shape[1] // 2] = l.reshape(l.shape[0] // 2, 2, l.shape[1] // 2, 2).mean((1, 3))
B = 16
bh, bw = h0 // B, w0 // B
med = np.median(lum[:bh * B, :bw * B].reshape(bh, B, bw, B).transpose(0, 2, 1, 3).reshape(bh, bw, -1), -1)
med = ndimage.maximum_filter(med, size=3)
body = ndimage.zoom(med, (h0 / bh, w0 / bw), order=1)[:h0, :w0]
body = np.maximum(body, 1e-6)
# master units: scene-linear; the floor relative to the subject's median body level
subj = np.median(med[med > np.percentile(med, 60)])
floor = 4.0 * subj
mx = ndimage.maximum_filter(lum, size=13)
core = (lum == mx) & (lum > K_CORE * body) & (lum > floor)
ys, xs = np.nonzero(core)
ys, xs = ys[(ys > 40) & (ys < h0 - 40) & (xs > 40) & (xs < w0 - 40)], xs[(ys > 40) & (ys < h0 - 40) & (xs > 40) & (xs < w0 - 40)]
print('glint cores', len(ys), 'subject level', float(subj), flush=True)
# control points: concentrated finest-band weight, moderate luminance, far from any glint
far = ndimage.distance_transform_edt(~core) > 24
cand = far & (conc[0] > 0.5) & (lum > body) & (lum < 2 * body) & (lum > 2 * subj)
cy, cx = np.nonzero(cand)
rng = np.random.default_rng(1)
pick = rng.choice(len(cy), size=min(len(cy), max(1000, len(ys))), replace=False) if len(cy) else []
cy, cx = cy[pick], cx[pick]

yy, xx = np.mgrid[-6:7, -6:7]
rr = np.hypot(yy, xx)
ring = (rr >= 2) & (rr <= 6)


def stats(py, px):
    rows = []
    for y, x in zip(py, px):
        own = frame[0][y, x]
        if own < 0:
            continue
        row = {'own': int(own)}
        for k in range(len(bands)):
            s = 2 ** k
            fy, fx = y / s, x / s
            # the ring's coefficients on band k's grid (at least the 3 x 3 around the core)
            if k == 0:
                sel_y, sel_x = (y + yy[ring]), (x + xx[ring])
            else:
                r = max(1, int(np.ceil(6 / s)))
                gy, gx = np.mgrid[-r:r + 1, -r:r + 1]
                d = np.hypot(gy * s, gx * s)
                m = (d <= 6) & ((d >= 2) | (k >= 2))
                sel_y, sel_x = int(round(fy)) + gy[m], int(round(fx)) + gx[m]
            hk, wk = arg[k].shape
            ok = (sel_y >= 0) & (sel_y < hk) & (sel_x >= 0) & (sel_x < wk)
            f = frame[k][sel_y[ok], sel_x[ok]]
            c = conc[k][sel_y[ok], sel_x[ok]]
            sel = (f >= 0) & np.isfinite(c) & (c >= 0.5)
            d = np.abs(f[sel] - own)
            row[f'b{k}'] = (float(np.median(d)) if len(d) else np.nan,
                            float(np.mean(d > 5)) if len(d) else np.nan,
                            float(np.mean(sel)))
        rows.append(row)
    return rows


def summary(rows):
    s = {'n': len(rows)}
    for k in range(len(bands)):
        a = np.array([r[f'b{k}'] for r in rows], np.float64)
        s[f'band{k}'] = {'median_abs_frames': round(float(np.nanmedian(a[:, 0])), 2),
                         'share_beyond_5_frames': round(float(np.nanmean(a[:, 1])), 3),
                         'share_selected': round(float(np.nanmean(a[:, 2])), 3)}
    return s


g = stats(ys, xs)
c = stats(cy, cx)
res = {'glints': summary(g), 'control_texture': summary(c), 'k_core': K_CORE, 'subject_level': float(subj),
       'origin': [ox, oy], 'frames': dims['frames']}
out.write_text(json.dumps(res, indent=1))
np.savez(out.with_suffix('.npz'), ys=ys, xs=xs, own=np.array([r['own'] for r in g]))
print(json.dumps(res, indent=1))
