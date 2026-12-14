"""Review of step-thin: the worst small tiles, not the median 256 px tile.

  python -I small_tiles.py <prefix> <W tag> <selection arm of W or -> <arm tag> [<arm tag> ...]

Reads the lane's kept extracts (C:/strehl-scratch/impl/step-thin/out/<tag>/roi<i>.npy, read only).
Per ROI: placement of each arm on W by the lane's method (256 px phase correlation, robust affine; tiles.py).
Then 64 px tiles on a 32 px grid (Hann, mean removed, green): T2 = Re sum C(W, X) / sum P(W) in B2 (0.15-0.30
cycles/px) and T3 in B3 (0.30-0.41), the fractional shift applied as a Fourier phase.
Kept tiles: W's B2 power over 30 x the ROI's noise floor (the 5th percentile of tile B2 power, ground or flat
subject), and for a windowed W the tile's focus (W's depth map) at least 40 units inside the window.
Prints per arm: count, median, p10, p1, min of T2 over kept tiles, and the five worst tiles (ROI y, x, T2, T3,
focus, power over floor). Writes <out>/<prefix>-small.json.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tiles as TL  # noqa: E402

LANE = pathlib.Path('C:/strehl-scratch/impl/step-thin')
OUT = pathlib.Path('C:/strehl-scratch/impl/review-step/analysis')
import os  # noqa: E402

S = 64
STEP = 32
SNR = float(os.environ.get('REVIEW_SNR', '20'))
f = np.fft.fftfreq(S)
FY, FX = np.meshgrid(f, f, indexing='ij')
FR = np.hypot(FY, FX)
M2 = (FR >= 0.15) & (FR < 0.30)
M3 = (FR >= 0.30) & (FR < 0.41)
WIN = np.outer(np.hanning(S), np.hanning(S))


def load(tag, i):
    return np.load(LANE / 'out' / tag / ('roi%d.npy' % i)).astype(np.float32)


def rois(tag):
    return json.loads((LANE / 'out' / tag / 'extract.json').read_text())['rois']


def geom(R, X):
    pts, sh = [], []
    for y, x in TL.grid(*R.shape[:2]):
        a = R[y:y + TL.T, x:x + TL.T, 1].astype(np.float64)
        b = X[y:y + TL.T, x:x + TL.T, 1].astype(np.float64)
        if a.std() < 1e-4 or b.std() < 1e-4:
            continue
        sy, sx, pk = TL.phase_shift(a, b)
        if pk > 0.05 and abs(sy) < 24 and abs(sx) < 24:
            pts.append((y + TL.T / 2, x + TL.T / 2))
            sh.append((sy, sx))
    return TL.fit_affine(pts, sh)


def spec(t):
    return np.fft.fft2(WIN * (t - t.mean()))


def focus_map(wtag, sel):
    d = LANE / 'out' / wtag
    p = d / 'result.depth.tif'
    if not p.exists():
        return None
    dm = tifffile.TiffFile(str(p)).pages[0].asarray().astype(np.float64)
    meta = json.loads((d / 'result.depth.json').read_text())
    cell = meta['cell_plane_px'] * 2
    tg = None
    if sel != '-':
        tg = json.loads((LANE / 'logs' / ('selection-%s.json' % sel)).read_text())['targets']
    return dm, cell, tg


def main(prefix, wtag, sel, arms):
    OUT.mkdir(parents=True, exist_ok=True)
    fm = focus_map(wtag, sel)
    res = dict(W=wtag, arms={}, rois={})
    for i, (y0, x0, h, w) in enumerate(rois(wtag)):
        W = load(wtag, i)
        Wg = W[..., 1].astype(np.float64)
        pos = [(y, x) for y in range(16, h - S - 16, STEP) for x in range(16, w - S - 16, STEP)]
        PW, FW = [], {}
        for y, x in pos:
            F = spec(Wg[y:y + S, x:x + S])
            FW[(y, x)] = F
            PW.append(float(np.sum(np.abs(F[M2]) ** 2)))
        PW = np.array(PW)
        # a level-dependent noise floor: tiles binned by green mean level (log), the 10th percentile of B2 power in
        # each bin (mostly defocused or flat tiles, where B2 power is noise), interpolated per tile
        lv = np.array([max(float(Wg[y:y + S, x:x + S].mean()), 1e-6) for y, x in pos])
        edges = np.quantile(np.log(lv), np.linspace(0, 1, 21))
        b = np.clip(np.searchsorted(edges, np.log(lv)) - 1, 0, 19)
        cen = np.array([np.log(lv[b == k]).mean() if np.any(b == k) else np.nan for k in range(20)])
        flo = np.array([np.percentile(PW[b == k], 10) if np.any(b == k) else np.nan for k in range(20)])
        ok = np.isfinite(cen) & np.isfinite(flo)
        floor = np.exp(np.interp(np.log(lv), cen[ok], np.log(flo[ok])))
        foc = []
        for y, x in pos:
            fz = None
            if fm is not None:
                dm, cell, tg = fm
                c = dm[(y0 + y) // cell:(y0 + y + S) // cell + 1, (x0 + x) // cell:(x0 + x + S) // cell + 1]
                c = c[np.isfinite(c) & (c >= 0)]
                if c.size and tg is not None:
                    fz = float(np.interp(np.median(c), np.arange(len(tg)), tg))
            foc.append(fz)
        keep = PW > SNR * floor
        if fm is not None and fm[2] is not None:
            tg = fm[2]
            lo, hi = tg[0] + 40, tg[-1] - 40
            keep &= np.array([fz is not None and lo <= fz <= hi for fz in foc])
        idx = np.nonzero(keep)[0]
        res['rois'][i] = dict(kept=int(len(idx)), of=len(pos))
        print('%s roi%d: %d of %d small tiles kept (W B2 power > %g x level floor%s)' % (
            prefix, i, len(idx), len(pos), SNR, ', in window' if fm is not None and fm[2] is not None else ''))
        for tag in arms:
            X = load(tag, i)
            g = geom(W, X)
            Xg = X[..., 1].astype(np.float64)
            rows = []
            for j in idx:
                y, x = pos[j]
                sy, sx = TL.shift_at(g, y + S / 2, x + S / 2)
                iy, ix = int(round(sy)), int(round(sx))
                if y + iy < 0 or x + ix < 0 or y + iy + S > h or x + ix + S > w:
                    continue
                FXs = spec(Xg[y + iy:y + iy + S, x + ix:x + ix + S]) * np.exp(
                    2j * np.pi * (FY * (sy - iy) + FX * (sx - ix)))
                F = FW[(y, x)]
                C = (F * np.conj(FXs)).real
                t2 = float(C[M2].sum() / np.sum(np.abs(F[M2]) ** 2))
                t3 = float(C[M3].sum() / max(np.sum(np.abs(F[M3]) ** 2), 1e-30))
                rows.append((t2, t3, y, x, foc[j], float(PW[j] / floor[j])))
            rows.sort()
            t2 = np.array([r[0] for r in rows])
            s = dict(n=len(rows), median=float(np.median(t2)), p10=float(np.percentile(t2, 10)),
                     p1=float(np.percentile(t2, 1)), min=float(t2.min()), geom_rms=g['rms'],
                     worst=[dict(y=r[2], x=r[3], T2=r[0], T3=r[1], focus=r[4], snr=r[5]) for r in rows[:8]])
            res['arms'].setdefault(tag, {})[i] = s
            print('  %-9s n %4d  T2 median %.3f p10 %.3f p1 %.3f min %.3f (geom rms %.2f)' % (
                tag, s['n'], s['median'], s['p10'], s['p1'], s['min'], g['rms']))
            for r in rows[:5]:
                print('      y %4d x %4d T2 %.3f T3 %.3f focus %s P/floor %.0f' % (
                    r[2], r[3], r[0], r[1], None if r[4] is None else round(r[4]), r[5]))
    (OUT / ('%s-small.json' % prefix)).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
