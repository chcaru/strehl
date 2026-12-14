"""Review of step-thin: the halved full-depth scarab against the whole, on the review's own renders.

  python -I fulldepth.py <W tag> <X tag> [<rung W tag> <rung-free W tag>]

Masters: C:/strehl-scratch/impl/review-step/out/<tag>/master.npy (the subject box of the linear master, float16).
Placement: per 256 px tile phase correlation on green, robust affine (the lane's tiles.py), rms reported.
1. 256 px tiles (the lane's measure): T in B1/B2/B3, green, on subject tiles whose W B2 power is over 100 x the
   level floor (small_tiles.py's floor, on 256 px tiles); median and 10th percentile; the worst five.
2. 64 px tiles on a 32 px grid, same floor rule: median, p10, p1, min of T2; the worst eight with positions.
3. If a rung W and a rung-free W are named: glint tiles = 64 px tiles where those two differ most (top 2 % of
   display difference), and T2 of X against W on just those tiles.
Positions are in box coordinates (add the box origin in box.txt for master pixels).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tiles as TL  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/impl/review-step/out')
f64 = np.fft.fftfreq(64)
FY6, FX6 = np.meshgrid(f64, f64, indexing='ij')
FR6 = np.hypot(FY6, FX6)
B = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.41)}
M6 = {k: (FR6 >= lo) & (FR6 < hi) for k, (lo, hi) in B.items()}
W6 = np.outer(np.hanning(64), np.hanning(64))


def load(tag):
    return np.load(OUT / tag / 'master.npy')


def geom(R, X):
    pts, sh = [], []
    for y, x in TL.grid(*R.shape[:2]):
        a = R[y:y + 256, x:x + 256, 1].astype(np.float64)
        if a.std() < 1e-4:
            continue
        b = X[y:y + 256, x:x + 256, 1].astype(np.float64)
        sy, sx, pk = TL.phase_shift(a, b)
        if pk > 0.05 and abs(sy) < 24 and abs(sx) < 24:
            pts.append((y + 128, x + 128))
            sh.append((sy, sx))
    return TL.fit_affine(pts, sh)


def level_floor(P, lv):
    edges = np.quantile(np.log(lv), np.linspace(0, 1, 21))
    b = np.clip(np.searchsorted(edges, np.log(lv)) - 1, 0, 19)
    cen = np.array([np.log(lv[b == k]).mean() if np.any(b == k) else np.nan for k in range(20)])
    flo = np.array([np.percentile(P[b == k], 10) if np.any(b == k) else np.nan for k in range(20)])
    ok = np.isfinite(cen) & np.isfinite(flo)
    return np.exp(np.interp(np.log(lv), cen[ok], np.log(flo[ok])))


def main(wtag, xtag, rw=None, rf=None):
    Wm = load(wtag)
    Xm = load(xtag)
    g = geom(Wm, Xm)
    print('%s vs %s: placement rms %.3f px over %d of %d tiles' % (xtag, wtag, g['rms'], g['used'], g['of']))
    H, Wd = Wm.shape[:2]
    Wg = Wm[..., 1].astype(np.float64)
    Xg = Xm[..., 1].astype(np.float64)
    res = dict(W=wtag, X=xtag, geom=g)
    # 1. 256 px tiles
    rows = []
    for y, x in TL.grid(H, Wd):
        FW = TL.spec(Wm[y:y + 256, x:x + 256, 1:2])
        FXc = TL.cut(Xm[..., 1:2], g, y, x)
        if FXc is None:
            continue
        C = TL.bandsum((FW * np.conj(FXc)).real)
        P = TL.bandsum(np.abs(FW) ** 2)
        rows.append(dict(y=y, x=x, lv=max(float(Wg[y:y + 256, x:x + 256].mean()), 1e-6), P2=float(P['B2'][0]),
                         **{'T' + k: float(C[k][0] / P[k][0]) for k in B}))
    fl = level_floor(np.array([r['P2'] for r in rows]), np.array([r['lv'] for r in rows]))
    tx = [r for r, f in zip(rows, fl) if r['P2'] > 100 * f]
    s = '  256 px tiles kept %d of %d:' % (len(tx), len(rows))
    for k in B:
        v = np.array([r['T' + k] for r in tx])
        s += ' %s %.3f [p10 %.3f]' % (k, np.median(v), np.percentile(v, 10))
    print(s)
    tx.sort(key=lambda r: r['TB2'])
    print('  worst 256 px:', ', '.join('(%d,%d) %.3f' % (r['y'], r['x'], r['TB2']) for r in tx[:5]))
    res['t256'] = dict(n=len(tx), **{k: float(np.median([r['T' + k] for r in tx])) for k in B},
                       p10_B2=float(np.percentile([r['TB2'] for r in tx], 10)),
                       worst=[(r['y'], r['x'], r['TB2']) for r in tx[:8]])
    # 2. 64 px tiles
    pos = [(y, x) for y in range(48, H - 112, 32) for x in range(48, Wd - 112, 32)]
    P2, lv, T2, T3 = [], [], [], []
    for y, x in pos:
        a = Wg[y:y + 64, x:x + 64]
        F = np.fft.fft2(W6 * (a - a.mean()))
        sy, sx = TL.shift_at(g, y + 32, x + 32)
        iy, ix = int(round(sy)), int(round(sx))
        b = Xg[y + iy:y + iy + 64, x + ix:x + ix + 64]
        FXs = np.fft.fft2(W6 * (b - b.mean())) * np.exp(2j * np.pi * (FY6 * (sy - iy) + FX6 * (sx - ix)))
        C = (F * np.conj(FXs)).real
        p2 = float(np.sum(np.abs(F[M6['B2']]) ** 2))
        P2.append(p2)
        lv.append(max(float(a.mean()), 1e-6))
        T2.append(float(C[M6['B2']].sum() / max(p2, 1e-30)))
        T3.append(float(C[M6['B3']].sum() / max(np.sum(np.abs(F[M6['B3']]) ** 2), 1e-30)))
    P2, lv, T2, T3 = map(np.array, (P2, lv, T2, T3))
    fl = level_floor(P2, lv)
    k = P2 > 100 * fl
    t = T2[k]
    print('  64 px tiles kept %d of %d: T2 median %.3f p10 %.3f p1 %.3f min %.3f; T3 median %.3f' % (
        k.sum(), len(pos), np.median(t), np.percentile(t, 10), np.percentile(t, 1), t.min(), np.median(T3[k])))
    idx = np.nonzero(k)[0]
    order = idx[np.argsort(T2[idx])]
    print('  worst 64 px:', ', '.join('(%d,%d) %.2f/%.2f snr %.0f' % (pos[j][0], pos[j][1], T2[j], T3[j],
                                                                       P2[j] / fl[j]) for j in order[:8]))
    res['t64'] = dict(n=int(k.sum()), median=float(np.median(t)), p10=float(np.percentile(t, 10)),
                      p1=float(np.percentile(t, 1)), min=float(t.min()),
                      worst=[(pos[j][0], pos[j][1], float(T2[j]), float(T3[j])) for j in order[:12]])
    # 3. glint tiles
    if rw and rf:
        A = load(rw)[..., 1].astype(np.float32)
        Bf = load(rf)[..., 1].astype(np.float32)
        gain = 0.9 / np.percentile(A[::8, ::8], 99.5)

        def disp(v):
            v = np.clip(gain * v, 0, 1)
            return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055) * 255

        dd = np.array([np.sqrt(np.mean((disp(A[y:y + 64, x:x + 64]) - disp(Bf[y:y + 64, x:x + 64])) ** 2))
                       for y, x in pos])
        q = np.percentile(dd, 98)
        gl = dd >= q
        print('  glint tiles (rung vs rung-free display difference >= %.1f levels, top 2 %%): %d; T2 median %.3f '
              'p10 %.3f min %.3f; T3 median %.3f' % (q, gl.sum(), np.median(T2[gl]), np.percentile(T2[gl], 10),
                                                    T2[gl].min(), np.median(T3[gl])))
        go = np.nonzero(gl)[0]
        go = go[np.argsort(T2[go])]
        print('  worst glint tiles:', ', '.join('(%d,%d) %.2f' % (pos[j][0], pos[j][1], T2[j]) for j in go[:8]))
        res['glint'] = dict(n=int(gl.sum()), threshold=float(q), median=float(np.median(T2[gl])),
                            p10=float(np.percentile(T2[gl], 10)), min=float(T2[gl].min()),
                            tiles=[(pos[j][0], pos[j][1]) for j in np.nonzero(gl)[0]],
                            worst=[(pos[j][0], pos[j][1], float(T2[j])) for j in go[:12]])
    p = OUT.parent / 'analysis'
    p.mkdir(exist_ok=True)
    (p / ('fd-%s-%s.json' % (wtag, xtag))).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:5])
