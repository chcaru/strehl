"""Lane step-gap: map a render onto the dense reference render by an affine field of tile shifts.

  python -I geomfit.py <ref tag> <tag> [<tag> ...]

Green of each master. Tiles of 256 px on a grid with a 256 px step, one tile in from the frame; tiles whose
reference has less than the 60th percentile of gradient energy are skipped (texture only). Per tile: phase
correlation of the Hann-windowed tiles (upsample 20). The shift s(y, x) with render(p + s) = ref(p) is fitted as
affine (s = c0 + c1 y + c2 x per axis) by least squares, twice, dropping residuals over 0.75 px. Writes
C:/strehl-scratch/impl/step-gap/geom/<tag>.geom.json: cy, cx (coefficients on [1, y, x]), n, of, rms, scale (per
channel exposure ratio render / ref over the textured tiles' means: 1 for renders of one capture, recorded as a check),
and mag (1 + mean of the field's diagonal derivatives: the render's magnification over the reference's).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

SCR = pathlib.Path('C:/strehl-scratch/impl/step-gap')
T = 256
HANN = (np.hanning(T)[:, None] * np.hanning(T)[None, :]).astype(np.float32)


def load(tag):
    return tifffile.imread(str(SCR / 'out' / tag / 'master.tiff'), maxworkers=4)[..., :3].astype(np.float32)


def main(ref, *tags):
    r = load(ref)
    rg = r[..., 1]
    h, w = rg.shape
    pts = [(y, x) for y in range(T, h - 2 * T, T) for x in range(T, w - 2 * T, T)]
    en = np.array([float((np.diff(rg[y:y + T, x:x + T], axis=1) ** 2).mean()) for y, x in pts])
    pts = [p for p, e in zip(pts, en) if e >= np.percentile(en, 60)]
    out = SCR / 'geom'
    out.mkdir(exist_ok=True)
    (out / ('%s.geom.json' % ref)).write_text(json.dumps(dict(cy=[0, 0, 0], cx=[0, 0, 0], n=0, of=0, rms=0,
                                                              scale=[1, 1, 1], mag=1.0, ref=ref)) + '\n')
    for t in tags:
        m = load(t)
        g = m[..., 1]
        rows = []
        for y, x in pts:
            a = rg[y:y + T, x:x + T]
            b = g[y:y + T, x:x + T]
            s, _, _ = phase_cross_correlation((a - a.mean()) * HANN, (b - b.mean()) * HANN, upsample_factor=20,
                                              normalization=None)
            rows.append((y + T / 2, x + T / 2, -s[0], -s[1]))
        A = np.array(rows)
        keep = np.ones(len(A), bool)
        for _ in range(2):
            X = np.c_[np.ones(keep.sum()), A[keep, 0], A[keep, 1]]
            cy = np.linalg.lstsq(X, A[keep, 2], rcond=None)[0]
            cx = np.linalg.lstsq(X, A[keep, 3], rcond=None)[0]
            Xa = np.c_[np.ones(len(A)), A[:, 0], A[:, 1]]
            res = np.hypot(Xa @ cy - A[:, 2], Xa @ cx - A[:, 3])
            keep = res <= 0.75
        rms = float(np.sqrt(np.mean(res[keep] ** 2)))
        sc = []
        for c in range(3):
            num = np.mean([m[y:y + T, x:x + T, c].mean() for y, x in pts])
            den = np.mean([r[y:y + T, x:x + T, c].mean() for y, x in pts])
            sc.append(float(num / den))
        mag = 1 + 0.5 * (cy[1] + cx[2])
        (out / ('%s.geom.json' % t)).write_text(json.dumps(dict(cy=cy.tolist(), cx=cx.tolist(), n=int(keep.sum()),
                                                                of=len(A), rms=rms, scale=sc, mag=float(mag),
                                                                ref=ref)) + '\n')
        print('%s: shift at centre %.2f, %.2f; mag %.5f; rms %.3f px over %d of %d tiles; exposure %s' % (
            t, cy[0] + cy[1] * h / 2 + cy[2] * w / 2, cx[0] + cx[1] * h / 2 + cx[2] * w / 2, mag, rms, keep.sum(),
            len(A), ' '.join('%.4f' % v for v in sc)), flush=True)
        del m


if __name__ == '__main__':
    main(*sys.argv[1:])
