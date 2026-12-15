"""Lane restore-short: how far a short stack's picture is from its long sibling's, tile by tile.

  python -I compare.py <out.json> <R tag> <X tag> [<X tag> ...]
  python -I compare.py control <R tag>

Masters: C:/strehl-scratch/impl/restore-short/out/<tag>/master.tiff (linear, float, the same subject and framing).
R is the reference (the long sibling); every X is placed on R by lane step-thin's tiles.py (per-tile phase correlation
on green, an affine fit, the fraction as a Fourier phase).

Tiles: 256 px on R's grid. Classes from R alone, fixed before any X is read: subject = green level over 0.05 of the
99th-percentile tile level; textured = the top fifth of subject tiles by green B2 power over level squared; smooth =
the lowest third.
Per tile and band (B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.41 cycles/px): green transfer T = Re sum C(R, X) / sum P(R)
(1 when X reproduces R's content; under 1 a blur or a gap; noise X does not share with R does not raise it) and own
power P(X) / P(R) (over 1: X carries more power there, a stronger lift or more noise).
Prints and writes medians and the 10th percentile over textured tiles, and the own-power median over smooth tiles.

control: X = R blurred by a Gaussian of sigma 0.6 px (must read T well under 1 in B3 and P under 1), and X = R plus
the identity (T 1, P 1); run before trusting any pair.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'step-thin' / 'scripts'))
import tiles as TL  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/impl/restore-short/out')


def load(tag):
    return tifffile.imread(str(OUT / tag / 'master.tiff')).astype(np.float32)


def geom(R, X, where=None):
    """Affine placement of X on R; `where`, a list of tile rows, limits the fit to those tiles."""
    pts, sh = [], []
    for y, x in (TL.grid(*R.shape[:2]) if where is None else [(r['y'], r['x']) for r in where]):
        a = R[y:y + TL.T, x:x + TL.T, 1].astype(np.float64)
        b = X[y:y + TL.T, x:x + TL.T, 1].astype(np.float64)
        if a.std() < 1e-4 or b.std() < 1e-4:
            continue
        sy, sx, pk = TL.phase_shift(a, b)
        if pk > 0.05 and abs(sy) < 24 and abs(sx) < 24:
            pts.append((y + TL.T / 2, x + TL.T / 2))
            sh.append((sy, sx))
    return TL.fit_affine(pts, sh)


def classes(R):
    rows = []
    for y, x in TL.grid(*R.shape[:2]):
        t = R[y:y + TL.T, x:x + TL.T]
        lv = float(t[..., 1].mean())
        P = TL.bandsum(np.abs(TL.spec(t)) ** 2)
        rows.append(dict(y=y, x=x, level=lv, b2=float(P['B2'][1])))
    top = np.percentile([r['level'] for r in rows], 99)
    subj = [r for r in rows if r['level'] > 0.05 * top]
    rel = np.array([r['b2'] / max(r['level'], 1e-9) ** 2 for r in subj])
    hi, lo = np.percentile(rel, 80), np.percentile(rel, 33)
    tex = [r for r, v in zip(subj, rel) if v >= hi]
    smo = [r for r, v in zip(subj, rel) if v <= lo]
    return tex, smo


def measure(R, X, tex, smo, g):
    def one(rows):
        out = []
        for r in rows:
            FX = TL.cut(X, g, r['y'], r['x'])
            if FX is None:
                continue
            FR = TL.spec(R[r['y']:r['y'] + TL.T, r['x']:r['x'] + TL.T])
            C = TL.bandsum((FR * np.conj(FX)).real)
            PR = TL.bandsum(np.abs(FR) ** 2)
            PX = TL.bandsum(np.abs(FX) ** 2)
            out.append({k: (float(C[k][1] / PR[k][1]), float(PX[k][1] / PR[k][1])) for k in TL.BANDS})
        return out
    t, s = one(tex), one(smo)
    res = dict(textured=len(t), smooth=len(s))
    for k in TL.BANDS:
        tv = np.array([v[k][0] for v in t])
        pv = np.array([v[k][1] for v in t])
        ps = np.array([v[k][1] for v in s])
        res[k] = dict(T=float(np.median(tv)), T10=float(np.percentile(tv, 10)), P=float(np.median(pv)),
                      Psmooth=float(np.median(ps)))
    return res


def words(name, r):
    return '%s: %d textured, %d smooth; ' % (name, r['textured'], r['smooth']) + '; '.join(
        '%s T %.3f [%.3f] P %.3f smooth P %.3f' % (k, r[k]['T'], r[k]['T10'], r[k]['P'], r[k]['Psmooth'])
        for k in TL.BANDS)


def in_window(rtag, manifest, lo, hi, rows):
    """Lane step-thin's rule for a window against the whole: keep tiles whose focus (the median of R's depth map
    cells over the tile, fractional frames mapped to R's focus positions) lies in [lo, hi] lens units."""
    with tifffile.TiffFile(str(OUT / rtag / 'result.depth.tif')) as t:
        dm = t.pages[0].asarray().astype(np.float64)
    meta = json.loads((OUT / rtag / 'result.depth.json').read_text())
    cell = meta['cell_plane_px'] * meta['plane_px_sensor_px']
    tg = json.loads(pathlib.Path(manifest).read_text(encoding='utf-8'))['focus_positions']
    keep = []
    for r in rows:
        c = dm[r['y'] // cell:(r['y'] + TL.T) // cell, r['x'] // cell:(r['x'] + TL.T) // cell]
        c = c[np.isfinite(c) & (c >= 0)]
        if c.size and lo <= np.interp(np.median(c), np.arange(len(tg)), tg) <= hi:
            keep.append(r)
    return keep


def main():
    if sys.argv[1] == 'window':
        # window <out.json> <R tag> <R manifest.json> <lo> <hi> <X tag> ...
        out, rtag, manifest, lo, hi, xtags = (sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]),
                                              float(sys.argv[6]), sys.argv[7:])
        R = load(rtag)
        tex, smo = classes(R)
        tex, smo = in_window(rtag, manifest, lo, hi, tex), in_window(rtag, manifest, lo, hi, smo)
        allin = in_window(rtag, manifest, lo, hi, [dict(y=y, x=x) for y, x in TL.grid(*R.shape[:2])])
        res = dict(ref=rtag, window=[lo, hi], arms={})
        for xt in xtags:
            X = load(xt)
            g = geom(R, X, allin)
            r = measure(R, X, tex, smo, g)
            r['placement_rms'] = g['rms']
            res['arms'][xt] = r
            print(words('%s on %s, tiles focused in %.0f-%.0f (placement rms %.3f px)' % (xt, rtag, lo, hi, g['rms']),
                        r), flush=True)
            del X
        pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')
        return
    if sys.argv[1] == 'control':
        R = load(sys.argv[2])
        tex, smo = classes(R)
        ident = dict(cy=[0.0, 0.0, 0.0], cx=[0.0, 0.0, 0.0])
        print(words('identity', measure(R, R, tex, smo, ident)))
        B = np.stack([gaussian_filter(R[..., c], 0.6) for c in range(3)], -1)
        print(words('blur 0.6 px', measure(R, B, tex, smo, ident)))
        return
    out, rtag, xtags = sys.argv[1], sys.argv[2], sys.argv[3:]
    R = load(rtag)
    tex, smo = classes(R)
    res = dict(ref=rtag, arms={})
    for xt in xtags:
        X = load(xt)
        g = geom(R, X)
        r = measure(R, X, tex, smo, g)
        r['placement_rms'] = g['rms']
        res['arms'][xt] = r
        print(words('%s on %s (placement rms %.3f px)' % (xt, rtag, g['rms']), r), flush=True)
        del X
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main()
