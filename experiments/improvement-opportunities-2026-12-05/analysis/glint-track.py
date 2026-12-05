"""Follow glints through focus in the cube written by glint-cache.py and measure their shape.

  python glint-track.py <cache folder> <out.npz> [K neighbours each side, default 7] [max seeds per frame]

A glint is the image of the lamp in a small patch of cuticle: close to a point source, bright in
the short exposure, on a dark body. Each glint is seeded in the frame where it peaks (a compact
local maximum that is brighter there than at the same place in the neighbouring frames), then
measured in the K frames either side at the position the frame-to-frame similarities predict.

Per measurement: adaptive (Gaussian-matched) centroid and covariance, the weighted flux, aperture
means per colour and the peak. Windows are 31 px; the background is the median of the window's
outer ring. Two kinds of covariance are kept:
  * per colour (red, green or blue photosites alone): honest about wavelength, but one colour's
    lattice undersamples a glint in focus (the control shows green-only moments fail below about
    1.5 px^2), so these are used on the defocused wings only;
  * all photosites, each divided by the glint's own colour (the median red/green and blue/green
    aperture ratio over the frames where the glint is defocused enough to be sampled): valid in
    focus (control: 0.6 px^2 read as 0.60).
The tracker follows each glint: the position carried to the next frame is the measured centroid.

Control (printed first): synthetic elliptical Gaussians of known covariance at random sub-pixel
phases with photon-like noise, read on the green checkerboard and on all sites.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

HALF = 15
N = 2 * HALF + 1
YY, XX = np.mgrid[-HALF:HALF + 1, -HALF:HALF + 1].astype(np.float32)
RING = (np.hypot(YY, XX) > 12.5)


def adaptive(v, green, y0, x0, iters=14):
    """v (n,N,N) background-subtracted; green (n,N,N) bool or float site weights; y0,x0 (n,) start
    offsets in px. -> cen (n,2), C (n,3: yy,xx,yx), S (n,), ok (n,)"""
    n = len(v)
    cy, cx = y0.astype(np.float32).copy(), x0.astype(np.float32).copy()
    cyy = np.full(n, 2.25, np.float32)
    cxx = np.full(n, 2.25, np.float32)
    cyx = np.zeros(n, np.float32)
    g = green.astype(np.float32)
    S = np.zeros(n, np.float32)
    for _ in range(iters):
        det = np.maximum(cyy * cxx - cyx * cyx, 1e-3)
        iyy, ixx, iyx = cxx / det, cyy / det, -cyx / det
        dy = YY[None] - cy[:, None, None]
        dx = XX[None] - cx[:, None, None]
        q = iyy[:, None, None] * dy * dy + ixx[:, None, None] * dx * dx + 2 * iyx[:, None, None] * dy * dx
        w = np.exp(-0.5 * np.minimum(q, 60)) * g
        wv = w * v
        S = wv.sum((1, 2))
        Ssafe = np.where(np.abs(S) > 1e-6, S, 1)
        my = (wv * dy).sum((1, 2)) / Ssafe
        mx = (wv * dx).sum((1, 2)) / Ssafe
        myy = (wv * dy * dy).sum((1, 2)) / Ssafe
        mxx = (wv * dx * dx).sum((1, 2)) / Ssafe
        myx = (wv * dy * dx).sum((1, 2)) / Ssafe
        cy = np.clip(cy + my, -6, 6)
        cx = np.clip(cx + mx, -6, 6)
        cyy = np.clip(2 * (myy - my * my), 0.15, 80)
        cxx = np.clip(2 * (mxx - mx * mx), 0.15, 80)
        lim = 0.98 * np.sqrt(cyy * cxx)
        cyx = np.clip(2 * (myx - my * mx), -lim, lim)
    ok = (S > 0) & (cyy > 0.16) & (cxx > 0.16) & (cyy < 79) & (cxx < 79) & (np.abs(cy) < 5.9) & (np.abs(cx) < 5.9)
    return np.stack([cy, cx], 1), np.stack([cyy, cxx, cyx], 1), S, ok


def control(rng):
    n = 400
    truth = np.array([[1.0, 0.7, 0.2], [0.8, 1.6, -0.3], [2.5, 2.5, 0.0], [0.6, 0.6, 0.0]], np.float32)
    rows = []
    for cyy, cxx, cyx in truth:
        oy, ox = rng.uniform(-0.5, 0.5, n).astype(np.float32), rng.uniform(-0.5, 0.5, n).astype(np.float32)
        det = cyy * cxx - cyx * cyx
        dy = YY[None] - oy[:, None, None]
        dx = XX[None] - ox[:, None, None]
        q = (cxx * dy * dy + cyy * dx * dx - 2 * cyx * dy * dx) / det
        img = 600 * np.exp(-0.5 * q)
        img = rng.poisson(np.maximum(img, 0) * 4 + 8).astype(np.float32) / 4 - 2  # ~4 e-/DN, small pedestal
        parity = rng.integers(0, 2, n)
        green = ((np.round(YY + XX).astype(int)[None] + parity[:, None, None]) % 2) == 1
        img -= np.median(img[:, RING], axis=1)[:, None, None]
        for arm, mask in (('green sites', green), ('all sites', np.ones_like(green))):
            cen, C, S, ok = adaptive(img, mask, np.zeros(n, np.float32), np.zeros(n, np.float32))
            rows.append({'arm': arm, 'truth': [float(cyy), float(cxx), float(cyx)],
                         'read_median': np.median(C[ok], 0).round(3).tolist(),
                         'read_scatter': C[ok].std(0).round(3).tolist(), 'ok': int(ok.sum()),
                         'centroid_rms': float(np.sqrt(((cen[ok] - np.stack([oy, ox], 1)[ok]) ** 2).mean()))})
    return rows


def carry(p, fit, shape, inverse=False):
    """Carry points p (n,2: y,x) of frame i to frame i+1 with pair fit (or back with inverse)."""
    cy, cx = shape[0] / 2, shape[1] / 2
    y, x = p[:, 0] - cy, p[:, 1] - cx
    s, r = fit['scale_ppm'] * 1e-6, fit['rot_urad'] * 1e-6
    dy = fit['ty'] + s * y + r * x
    dx = fit['tx'] + s * x - r * y
    sign = -1 if inverse else 1
    return np.stack([p[:, 0] + sign * dy, p[:, 1] + sign * dx], 1)


def patches(cube, j, p, shape, black, letter):
    iy, ix = np.round(p[:, 0]).astype(int), np.round(p[:, 1]).astype(int)
    inside = (iy > HALF + 1) & (iy < shape[0] - HALF - 1) & (ix > HALF + 1) & (ix < shape[1] - HALF - 1) & np.isfinite(p).all(1)
    idx = np.nonzero(inside)[0]
    if not len(idx):
        return idx, None, None, None, None, None, None
    frame = cube[j]
    v = np.stack([frame[a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy[idx], ix[idx])]).astype(np.float32) - black
    par_y = (iy[idx][:, None, None] + YY[None].astype(int)) % 2
    par_x = (ix[idx][:, None, None] + XX[None].astype(int)) % 2
    col = letter[par_y, par_x]
    green = col == 'G'
    bg = np.array([np.median(v[a][RING & green[a]]) for a in range(len(idx))], np.float32)
    v = v - bg[:, None, None]
    fy, fx = (p[idx, 0] - iy[idx]).astype(np.float32), (p[idx, 1] - ix[idx]).astype(np.float32)
    return idx, v, col, fy, fx, iy[idx], ix[idx]


def main():
    cache = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2])
    K = int(sys.argv[3]) if len(sys.argv) > 3 else 7
    cap = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
    meta = json.loads((cache / 'meta.json').read_text())
    cube = np.load(cache / 'cube.npy', mmap_mode='r')
    F = len(meta['frames'])
    shape = cube.shape[1:]
    black = meta['black'][0]
    pat, cols = np.array(meta['pattern']), meta['colours']
    letter = np.array([[cols[pat[0, 0]], cols[pat[0, 1]]], [cols[pat[1, 0]], cols[pat[1, 1]]]])
    rng = np.random.default_rng(7)
    ctl = control(rng)
    print('control', json.dumps(ctl), flush=True)

    k = np.array([1, 2, 1], np.float32) / 4
    dets = []
    for i in range(F):
        lum = np.asarray(cube[i]).astype(np.float32) - black
        lum = ndimage.convolve1d(ndimage.convolve1d(lum, k, axis=0, mode='nearest'), k, axis=1, mode='nearest')
        sm = ndimage.gaussian_filter(lum, 1.0)
        mx = ndimage.maximum_filter(sm, size=9)
        ys, xs = np.nonzero((sm == mx) & (sm > 60))
        keep = (ys > 40) & (ys < shape[0] - 40) & (xs > 40) & (xs < shape[1] - 40)
        ys, xs = ys[keep], xs[keep]
        pk = sm[ys, xs]
        if len(ys):
            pts = np.stack([ys, xs], 1)
            tree = cKDTree(pts)
            iso = np.ones(len(ys), bool)
            for a, nb in enumerate(tree.query_ball_point(pts, 12)):
                for b in nb:
                    if b != a and pk[b] > 0.25 * pk[a]:
                        iso[a] = False
                        break
            ys, xs, pk = ys[iso], xs[iso], pk[iso]
        dets.append((np.stack([ys, xs], 1).astype(np.float32), pk))
        print('detect', i, meta['frames'][i]['focus'], len(ys), flush=True)

    # seeds: brighter here than at the carried position in either neighbour
    seeds, seed_peak = [], []
    for i in range(F):
        p, pk = dets[i]
        if not len(p):
            seeds.append(np.zeros((0, 2), np.float32)); seed_peak.append(np.zeros(0, np.float32))
            continue
        best = np.ones(len(p), bool)
        for j, inv in ((i + 1, False), (i - 1, True)):
            if j < 0 or j >= F or not len(dets[j][0]):
                continue
            q = carry(p, meta['pairs'][min(i, j)], shape, inverse=inv)
            dist, idx = cKDTree(dets[j][0]).query(q, distance_upper_bound=3.0)
            hit = np.isfinite(dist)
            best &= ~(hit & (dets[j][1][np.minimum(idx, len(dets[j][1]) - 1)] > pk))
        order = np.argsort(-pk[best])[:cap]
        seeds.append(p[best][order]); seed_peak.append(pk[best][order])
        print('seeds', i, int(best.sum()), flush=True)

    offs = list(range(-K, K + 1))
    O = len(offs)
    acc = {name: [] for name in ('frame', 'seed', 'peak0', 'pos', 'Cc', 'okc', 'ap', 'peak', 'gain', 'cen', 'C', 'S', 'ok', 'stamp')}
    for i in range(F):
        p0 = seeds[i]
        n = len(p0)
        if not n:
            continue
        pos = np.full((n, O, 2), np.nan, np.float64)
        Cc = np.full((n, O, 3, 3), np.nan, np.float32)   # per colour R,G,B: yy,xx,yx
        okc = np.zeros((n, O, 3), bool)
        ap = np.full((n, O, 3), np.nan, np.float32)
        peak = np.full((n, O), np.nan, np.float32)
        for direction in (1, -1):
            p = p0.astype(np.float64).copy()
            j = i
            while 0 <= j < F and abs(j - i) <= K:
                o = offs.index(j - i)
                if not (direction == -1 and j == i):
                    idx, v, col, fy, fx, iy, ix = patches(cube, j, p, shape, black, letter)
                    if len(idx):
                        rr = np.hypot(YY[None] - fy[:, None, None], XX[None] - fx[:, None, None])
                        for c, name in enumerate('RGB'):
                            m = (col == name)
                            c1, C1, S1, ok1 = adaptive(v, m, fy, fx)
                            Cc[idx, o, c], okc[idx, o, c] = C1, ok1
                            a = m & (rr < 9)
                            ap[idx, o, c] = (v * a).sum((1, 2)) / np.maximum(a.sum((1, 2)), 1)
                            if name == 'G':
                                move = ok1 & (np.hypot(c1[:, 0] - fy, c1[:, 1] - fx) < 3)
                                upd = p[idx].copy()
                                upd[move] = np.stack([iy, ix], 1)[move] + c1[move]
                                p[idx] = upd
                        peak[idx, o] = (v * (rr < 2.5)).max((1, 2))
                        pos[idx, o] = p[idx]
                nxt = j + direction
                if not 0 <= nxt < F:
                    break
                p = carry(p, meta['pairs'][min(j, nxt)], shape, inverse=(direction == -1))
                j = nxt
        # the glint's colour from frames where every lattice samples it
        size_g = 0.5 * (Cc[:, :, 1, 0] + Cc[:, :, 1, 1])
        good = okc[:, :, 1] & (size_g > 2.5) & (ap[:, :, 1] > 3)
        with np.errstate(invalid='ignore', divide='ignore'):
            rg = np.where(good, ap[:, :, 0] / ap[:, :, 1], np.nan)
            bg_ = np.where(good, ap[:, :, 2] / ap[:, :, 1], np.nan)
        gain = np.stack([np.nanmedian(rg, 1), np.ones(n), np.nanmedian(bg_, 1)], 1)
        gain = np.where(np.isfinite(gain) & (gain > 0.02), gain, np.nan)
        cen = np.full((n, O, 2), np.nan, np.float32)
        C = np.full((n, O, 3), np.nan, np.float32)
        S = np.full((n, O), np.nan, np.float32)
        ok = np.zeros((n, O), bool)
        stamp = np.full((min(n, 200), 7, 15, 15), np.nan, np.float32)
        for o, off in enumerate(offs):
            j = i + off
            if not 0 <= j < F:
                continue
            idx, v, col, fy, fx, iy, ix = patches(cube, j, pos[:, o], shape, black, letter)
            if not len(idx):
                continue
            g = np.ones_like(v)
            for c, name in enumerate('RGB'):
                g = np.where(col == name, gain[idx, c][:, None, None], g)
            usable = np.isfinite(g).all((1, 2))
            vn = np.where(np.isfinite(g), v / np.where(np.isfinite(g), g, 1), 0)
            c1, C1, S1, ok1 = adaptive(vn, np.ones_like(vn), fy, fx)
            cen[idx, o], C[idx, o], S[idx, o], ok[idx, o] = c1 + np.stack([iy, ix], 1), C1, S1, ok1 & usable
            if abs(off) <= 3:
                small = idx[idx < len(stamp)]
                stamp[small, off + 3] = vn[:len(small), HALF - 7:HALF + 8, HALF - 7:HALF + 8]
        acc['frame'].append(np.full(n, i)); acc['seed'].append(p0); acc['peak0'].append(seed_peak[i])
        for name, arr in (('pos', pos), ('Cc', Cc), ('okc', okc), ('ap', ap), ('peak', peak), ('gain', gain),
                          ('cen', cen), ('C', C), ('S', S), ('ok', ok)):
            acc[name].append(arr)
        acc['stamp'].append(stamp)
        print('measured', i, n, 'in-focus median size px^2', np.round(np.nanmedian(0.5 * (C[:, K, 0] + C[:, K, 1])), 3), flush=True)
    np.savez_compressed(out, **{name: np.concatenate(v) for name, v in acc.items() if name != 'stamp'},
                        offsets=np.array(offs), focus=np.array([f['focus'] for f in meta['frames']]),
                        shape=np.array(shape), control=json.dumps(ctl))
    np.save(str(out).replace('.npz', '-stamps.npy'), np.concatenate(acc['stamp']))
    np.save(str(out).replace('.npz', '-stamp-frames.npy'),
            np.concatenate([np.full(len(s_), f_) for s_, f_ in zip(acc['stamp'], sorted(set(np.concatenate(acc['frame']).tolist())))]))


if __name__ == '__main__':
    main()
