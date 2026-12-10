"""Resample lane E3: is the gather's phase pattern present in a real, fully folded master?

  python master_phase.py <warpmap.txt> <master.tiff> <result.depth.tif> [--block 32] [--out x.json]
                         [--crops <dir>] [--kernel catmull-rom]

A lock-in measurement on ONE master (no second arm). For every block of the master's green:
  * its in-focus plane k from the depth map (blocks whose cells disagree by more than one plane, or
    have no peak, are left out);
  * the source position of each of its pixels in plane k, exactly as fold.wgsl's gather_value computes
    it: x = 2 (Re(a' (X/2 - c)) + Re b + c), a' = a_k * k_cover (the cover scale recomputed from the map
    by align_cmd::cover_scale's bisection, margin 3 px), and its sub-pixel phase frac(x), frac(y);
  * the predicted power transfer of the gather in the band, the mean over the block's pixels of
    E_band |H_py(fy)|^2 |H_px(fx)|^2 (band weight f^-2 inside the band; the uniform weight is reported
    too);
  * the measured band power over the block's B1 power (B1 passes every phase alike, so the ratio
    removes brightness; what is left of the content is independent of phase and averages out over the
    ~147 px period).
The regression  log(P_B3 / P_B1) = c + beta * log(predicted |H|^2)  over blocks: beta = 1 if the master
carries one plane's gather modulation in full, 0 if the fold and the restoration hide it. Blocks are
kept on their B1 power (never on B3: selecting on the dependent variable would bias beta). Interval:
bootstrap over 256 px super-blocks.

Controls. (a) Phase scan: the same regression with (dx, dy) added to the phases, both in {0, 1/4,
1/2, 3/4}: beta must peak at (0, 0), change sign at (1/2, 1/2) and vanish at quarter offsets. (b) A
wrong plane: the placement of plane k + 9 instead of k. (c) B1 against B1's own prediction is not
available (flat); B2 is reported with its own, much smaller, prediction.
How it can be fooled: content correlated with the lattice at the ~147 px period (none expected); a
depth map that names the wrong plane lowers beta, so beta is a lower bound on the modulation of the
elected plane.
"""
import argparse
import json
import pathlib
import re
import struct
import sys

import numpy as np
import tifffile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kern  # noqa: E402

BANDS = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.50)}


def load_map(path):
    txt = open(path).read()
    gw, gh = map(int, re.search(r'^plane (\d+)x(\d+)', txt, re.M).groups())
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]
    placed = {int(i): (complex(f(p), f(q)), complex(f(r_), f(s_)))
              for i, p, q, r_, s_ in re.findall(r'^(\d+) placed (\S+) (\S+) (\S+) (\S+)', txt, re.M)}
    return gw, gh, placed


def cover_scale(placed, w, h, margin=3.0):
    cx, cy = w * 0.5, h * 0.5
    corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]

    def covers(k):
        for a, b in placed.values():
            for x, y in corners:
                q = a * k * complex(x - cx, y - cy) + b
                sx, sy = q.real + cx, q.imag + cy
                if not (sx >= margin and sy >= margin and sx <= w - 1 - margin and sy <= h - 1 - margin):
                    return False
        return True
    if covers(1.0):
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if covers(mid):
            lo = mid
        else:
            hi = mid
    return lo


def lut2d(name, band, slope, nphi=33, n=64):
    f1 = np.fft.fftfreq(n)
    fr = np.hypot(f1[:, None], f1[None, :])
    lo, hi = BANDS[band]
    axis = (np.abs(f1[:, None]) < 1.5 / n) | (np.abs(f1[None, :]) < 1.5 / n)
    w = ((fr >= lo) & (fr < hi) & ~axis) * np.maximum(fr, 1.0 / n) ** (-2.0 * slope)
    w = w / w.sum()
    phis = np.linspace(0, 1, nphi)
    H2 = np.abs(kern.response(name, phis, f1)) ** 2          # [phase, f]
    return phis, np.einsum('yx,py,qx->pq', w, H2, H2)         # [py, px]


def interp_lut(phis, lut, py, px):
    n = len(phis) - 1
    fy, fx = py * n, px * n
    iy, ix = np.clip(fy.astype(int), 0, n - 1), np.clip(fx.astype(int), 0, n - 1)
    ty, tx = fy - iy, fx - ix
    return ((1 - ty) * (1 - tx) * lut[iy, ix] + (1 - ty) * tx * lut[iy, ix + 1]
            + ty * (1 - tx) * lut[iy + 1, ix] + ty * tx * lut[iy + 1, ix + 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('map')
    ap.add_argument('master')
    ap.add_argument('depth')
    ap.add_argument('--block', type=int, default=32)
    ap.add_argument('--kernel', default='catmull-rom')
    ap.add_argument('--out', default='')
    ap.add_argument('--crops', default='')
    ap.add_argument('--tag', default='master')
    ap.add_argument('--keep-band', default='B1', help='blocks are kept on this band\'s power (never B3)')
    ap.add_argument('--keep-q', type=float, default=0.5, help='quantile of that power above which a block is kept')
    a = ap.parse_args()
    BL = a.block
    gw, gh, placed = load_map(a.map)
    kc = cover_scale(placed, gw, gh)
    M = tifffile.memmap(a.master)
    H, W = M.shape[:2]
    assert (W, H) == (2 * gw, 2 * gh), (W, H, gw, gh)
    side = json.load(open(a.depth.replace('.depth.tif', '.depth.json')))
    pages = tifffile.TiffFile(a.depth).pages
    foc, con = pages[0].asarray(), pages[1].asarray()
    cell = side['cell_plane_px']
    ox0, oy0 = side['analysis_origin_plane_px']
    cx, cy = gw * 0.5, gh * 0.5
    print('map %s: %d planes placed, cover scale %.6f (phase period %.1f px); master %d x %d; depth cells %d plane px' % (
        pathlib.Path(a.map).name[-28:], len(placed), kc, 1 / (1 - kc), W, H, cell))

    f1 = np.fft.fftfreq(BL)
    fr = np.hypot(f1[:, None], f1[None, :])
    axis = (np.abs(f1[:, None]) < 1.5 / BL) | (np.abs(f1[None, :]) < 1.5 / BL)
    masks = {b: (fr >= lo) & (fr < hi) & ~axis for b, (lo, hi) in BANDS.items()}
    hann = np.outer(np.hanning(BL), np.hanning(BL))
    nby, nbx = H // BL, W // BL
    P = {b: np.zeros((nby, nbx)) for b in BANDS}
    lvl = np.zeros((nby, nbx))
    for j in range(nby):
        g = np.asarray(M[j * BL:(j + 1) * BL, :nbx * BL, 1], np.float64)
        blk = g.reshape(BL, nbx, BL).transpose(1, 0, 2)
        lvl[j] = blk.mean((1, 2))
        z = np.abs(np.fft.fft2((blk - blk.mean((1, 2), keepdims=True)) * hann)) ** 2
        for b, mk in masks.items():
            P[b][j] = z[:, mk].sum(1)
    # in-focus plane per block
    kf = np.full((nby, nbx), -1, int)
    cb = BL // (2 * cell)                                     # cells per block side
    for j in range(nby):
        for i in range(nbx):
            c0y, c0x = (j * BL // 2 - oy0) // cell, (i * BL // 2 - ox0) // cell
            f = foc[max(c0y, 0):c0y + cb, max(c0x, 0):c0x + cb]
            c = con[max(c0y, 0):c0y + cb, max(c0x, 0):c0x + cb]
            if f.size == 0 or not (c > 0).all() or np.ptp(f) > 1.0:
                continue
            k = int(round(float(np.median(f))))
            if k in placed:
                kf[j, i] = k
    ok = (kf >= 0) & np.isfinite(lvl) & (P['B1'] > 0) & (P['B3'] > 0)
    assert a.keep_band in ('B1', 'B2')
    thr = np.quantile(P[a.keep_band][ok], a.keep_q)
    keep = ok & (P[a.keep_band] >= thr)
    jj, ii = np.nonzero(keep)
    print('blocks %d x %d of %d px; %d with one in-focus plane; %d kept (%s power above its %.2f quantile)' % (nby, nbx, BL, ok.sum(), keep.sum(), a.keep_band, a.keep_q))

    sub = (np.arange(4) + 0.5) * BL / 4 - 0.5                  # 4 x 4 pixel positions inside a block (half-integers)
    sub = np.round(sub)                                        # integer pixels: the phase is defined at pixels

    def phases(shift_k=0):
        """Mean phase samples per kept block: arrays [n, 4] of frac(y), frac(x)."""
        py = np.zeros((len(jj), 4))
        px = np.zeros((len(jj), 4))
        for n_, (j, i) in enumerate(zip(jj, ii)):
            k = kf[j, i] + shift_k
            if k not in placed:
                k = kf[j, i] - shift_k
            if k not in placed:
                k = kf[j, i]
            aa, bb = placed[k]
            aa = aa * kc
            X = i * BL + sub
            Y = j * BL + sub
            # rotation is zero in this map; keep the general form at the block centre for the cross terms
            xc, yc = i * BL + BL / 2, j * BL + BL / 2
            px[n_] = 2 * ((aa.real * (X / 2 - cx) - aa.imag * (yc / 2 - cy)) + bb.real + cx)
            py[n_] = 2 * ((aa.real * (Y / 2 - cy) + aa.imag * (xc / 2 - cx)) + bb.imag + cy)
        return py % 1.0, px % 1.0

    def predict(py, px, band, slope, dy=0.0, dx=0.0):
        phis, lut = lut2d(a.kernel, band, slope)
        v = interp_lut(phis, lut, ((py + dy) % 1.0)[:, :, None], ((px + dx) % 1.0)[:, None, :])
        return v.mean((1, 2))

    rng = np.random.default_rng(3)
    cluster = (jj * BL // 256) * 1000 + (ii * BL // 256)
    cl_ids = np.unique(cluster)
    cl_index = {c: np.nonzero(cluster == c)[0] for c in cl_ids}

    def fit(y, x, boot=200):
        def slope_of(idx):
            xx, yy = x[idx], y[idx]
            xx = xx - xx.mean()
            return float((xx * (yy - yy.mean())).sum() / (xx * xx).sum())
        b0 = slope_of(np.arange(len(y)))
        if not boot:
            return b0, None, None
        bs = []
        for _ in range(boot):
            pick = rng.choice(cl_ids, len(cl_ids))
            bs.append(slope_of(np.concatenate([cl_index[c] for c in pick])))
        return b0, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))

    py, px = phases()
    y3 = np.log(P['B3'][keep] / P['B1'][keep])
    y2 = np.log(P['B2'][keep] / P['B1'][keep])
    out = dict(args=vars(a), cover=kc, blocks=int(keep.sum()))
    for band, y in (('B3', y3), ('B2', y2)):
        for slope in (1.0, 0.0):
            x = np.log(predict(py, px, band, slope))
            b, lo, hi = fit(y, x)
            r = float(np.corrcoef(x, y)[0, 1])
            print('%s %s, band weight f^%d: beta %+.3f [%+.3f, %+.3f]; r %+.3f; predicted log-power sd %.3f (power range %.2f-%.2f), measured sd of log ratio %.3f' % (
                a.tag, band, -2 * slope, b, lo, hi, r, x.std(), np.exp(x.min()), np.exp(x.max()), y.std()))
            out['%s_slope%d' % (band, slope)] = dict(beta=b, lo=lo, hi=hi, r=r)
    print('phase scan (control a), B3, f^-2: beta with (dy, dx) added to the phases; rows dy = 0, 1/4, 1/2, 3/4')
    scan = np.zeros((4, 4))
    for u, dy in enumerate((0, .25, .5, .75)):
        for v, dx in enumerate((0, .25, .5, .75)):
            scan[u, v] = fit(y3, np.log(predict(py, px, 'B3', 1.0, dy, dx)), boot=0)[0]
        print('   ' + '  '.join('%+.3f' % s for s in scan[u]))
    out['scan'] = scan.tolist()
    pyw, pxw = phases(9)
    b, lo, hi = fit(y3, np.log(predict(pyw, pxw, 'B3', 1.0)))
    print('wrong plane (control b, k + 9): beta %+.3f [%+.3f, %+.3f]' % (b, lo, hi))
    out['wrong_plane'] = dict(beta=b, lo=lo, hi=hi)
    # how fast the pattern is lost when the plane is misnamed by d planes (the depth map's uncertainty)
    ps = {}
    for d in (-3, -2, -1, 1, 2, 3):
        pyd, pxd = phases(d)
        ps[d] = fit(y3, np.log(predict(pyd, pxd, 'B3', 1.0)), boot=0)[0]
    print('plane scan, beta with the placement of plane k + d: ' + '  '.join('d=%+d %+.3f' % (d, v) for d, v in sorted(ps.items())))
    out['plane_scan'] = {str(d): v for d, v in ps.items()}
    # the modulation by phase bin: median of log ratio, relative to the bin at phase (0, 0)
    fold_ = lambda p: np.minimum(p, 1 - p)
    qy, qx = fold_(py[:, 1]), fold_(px[:, 1])
    edges = np.linspace(0, 0.5, 4)
    tab = np.zeros((3, 3))
    prd = np.zeros((3, 3))
    xpred = np.log(predict(py, px, 'B3', 1.0))
    for u in range(3):
        for v in range(3):
            s = (qy >= edges[u]) & (qy < edges[u + 1] + 1e-9) & (qx >= edges[v]) & (qx < edges[v + 1] + 1e-9)
            tab[u, v] = np.median(y3[s])
            prd[u, v] = np.median(xpred[s])
    print('B3/B1 power by folded phase bin (rows phase y 0..0.5, columns phase x), relative to the first bin; predicted beside it')
    for u in range(3):
        print('   ' + '  '.join('%.3f' % v for v in np.exp(tab[u] - tab[0, 0])) + '   |   ' + '  '.join('%.3f' % v for v in np.exp(prd[u] - prd[0, 0])))
    out['bins'] = dict(measured=np.exp(tab - tab[0, 0]).tolist(), predicted=np.exp(prd - prd[0, 0]).tolist())
    if a.out:
        json.dump(out, open(a.out, 'w'), indent=1)
    if a.crops:
        from PIL import Image
        d = pathlib.Path(a.crops)
        d.mkdir(parents=True, exist_ok=True)
        # the 768 px window with the most kept blocks of one plane
        best = None
        wb = 768 // BL
        for j in range(0, nby - wb, 4):
            for i in range(0, nbx - wb, 4):
                sub_k = kf[j:j + wb, i:i + wb]
                kp = keep[j:j + wb, i:i + wb]
                if kp.sum() < 0.8 * wb * wb:
                    continue
                vals, cnt = np.unique(sub_k[kp], return_counts=True)
                score = cnt.max() / (wb * wb)
                if best is None or score > best[0]:
                    best = (score, j, i, int(vals[cnt.argmax()]))
        if best is None:
            print('no 768 px window of kept blocks: no crops')
            return
        _, j0, i0, k0 = best
        full = np.zeros((nby, nbx))
        full[jj, ii] = xpred
        ymap = np.full((nby, nbx), np.nan)
        ymap[jj, ii] = y3
        pm = full[j0:j0 + wb, i0:i0 + wb]
        ym = ymap[j0:j0 + wb, i0:i0 + wb]
        print('window origin (x %d, y %d), 768 px, plane %d on %.0f %% of it; correlation of the block maps there %.3f' % (
            i0 * BL, j0 * BL, k0, 100 * best[0], np.corrcoef(pm[np.isfinite(ym)], ym[np.isfinite(ym)])[0, 1]))
        def to8(m):
            lo_, hi_ = np.nanpercentile(m, [2, 98])
            return np.uint8(np.clip((np.nan_to_num(m, nan=lo_) - lo_) / (hi_ - lo_), 0, 1) * 255)
        maps = np.concatenate([np.kron(to8(pm), np.ones((8, 8), np.uint8)), np.kron(to8(ym), np.ones((8, 8), np.uint8))], 1)
        Image.fromarray(maps).save(d / ('%s-phase-maps-predicted-left-measured-right.png' % a.tag))
        # native crops at the sharpest and the softest predicted positions of the window (192 px each)
        sm = pm.copy()
        u_hi = np.unravel_index(np.argmax(sm[3:-3, 3:-3]), sm[3:-3, 3:-3].shape)
        u_lo = np.unravel_index(np.argmin(sm[3:-3, 3:-3]), sm[3:-3, 3:-3].shape)
        crops = []
        for nm, (u, v) in (('phase0', u_hi), ('phase05', u_lo)):
            yc_, xc_ = (j0 + u + 3) * BL + BL // 2, (i0 + v + 3) * BL + BL // 2
            c = np.asarray(M[yc_ - 96:yc_ + 96, xc_ - 96:xc_ + 96, 1], np.float64)
            crops.append((nm, xc_ - 96, yc_ - 96, c))
        white = max(np.percentile(c, 99.7) for _, _, _, c in crops)
        for nm, x_, y_, c in crops:
            im = np.uint8(np.clip(c / white, 0, 1) ** (1 / 2.2) * 255)
            Image.fromarray(im).save(d / ('%s-%s-x%d-y%d-192px.png' % (a.tag, nm, x_, y_)))
            print('crop %s origin (x %d, y %d) 192 px, green, white %.1f, gamma 2.2; predicted |H|^2 %.2f' % (nm, x_, y_, white, np.exp(sm[3:-3, 3:-3][u_hi if nm == 'phase0' else u_lo])))


if __name__ == '__main__':
    main()
