"""Colour-focus lane: register a crop's planes onto one reference plane (green), all channels alike.

  python register_crops.py <crop folder (extract_crops.py)> <out .npz> [--ref PLANE] [--planes lo:hi]

Adjacent planes are compared on green ((Ga + Gb) / 2): band-passed cross-correlation with phase-slope
refinement on 128 px blocks (stride 64), then a robust fit of translation + scale + rotation per pair.
Pair transforms are composed into the reference plane's lattice (a chain inside one crop: adjacent
planes share focus, planes far apart do not; chain error is reported by the closure test below) and
every channel is resampled once with a prefiltered cubic B-spline (scipy map_coordinates, order 3).
Nothing is done about red or blue against green: lateral colour stays as the planes hold it.

Output: cube (planes, 4 [R, Ga, Gb, B], S, S) float32 on the reference lattice, the crop without its
margin; clip (planes, S, S) bool resampled by nearest; targets; plane numbers; transforms; and the
residual block displacements of each plane against the next after registration (the control: must be
near zero, reported as rms).

Closure control: the direct estimate between planes k and k + 2 against the composition of the two
adjacent estimates (rms over blocks, px).
"""
import argparse
import glob
import pathlib

import numpy as np
import scipy.fft as sfft
from scipy import ndimage

B = 128
STRIDE = 64
CH = ('R', 'Ga', 'Gb', 'B')


def _freq(n):
    fy = np.fft.fftfreq(n)[:, None].astype(np.float32)
    fx = np.fft.rfftfreq(n)[None, :].astype(np.float32)
    return fy, fx


_FY, _FX = _freq(B)
_FR = np.hypot(_FY, _FX)
_BP = ((_FR >= 0.02) & (_FR < 0.30)).astype(np.float32)
_WG = np.full((B, B // 2 + 1), 2.0, np.float32)
_WG[:, 0] = 1
_WG[:, -1] = 1
_HANN = np.outer(np.hanning(B), np.hanning(B)).astype(np.float32)


def block_shifts(a, b, r=5):
    """a(p) ~ b(p - u): per block (centres, u (dy, dx), q)."""
    H, W = a.shape
    ys = list(range(0, H - B + 1, STRIDE))
    xs = list(range(0, W - B + 1, STRIDE))
    cen, U, Q = [], [], []
    ar = np.arange(-r, r + 1)
    for y in ys:
        for x in xs:
            ta = a[y:y + B, x:x + B]
            tb = b[y:y + B, x:x + B]
            Fa = sfft.rfft2((ta - ta.mean()) * _HANN)
            Fb = sfft.rfft2((tb - tb.mean()) * _HANN)
            X = Fa * np.conj(Fb) * _BP
            cc = sfft.irfft2(X, s=(B, B))
            win = cc[ar % B][:, ar % B]
            k = np.unravel_index(np.argmax(win), win.shape)
            den = np.sqrt(max(((np.abs(Fa) ** 2 * _BP * _WG).sum()) * ((np.abs(Fb) ** 2 * _BP * _WG).sum()), 1e-30)) / (B * B)
            q = win[k] / den
            dy, dx = float(k[0] - r), float(k[1] - r)
            x_ = X * np.exp(2j * np.pi * (_FY * dy + _FX * dx))
            w = np.abs(x_) * _WG
            ph = np.angle(x_)
            a11, a12, a22 = (w * _FY * _FY).sum(), (w * _FY * _FX).sum(), (w * _FX * _FX).sum()
            b1, b2 = (w * _FY * ph).sum(), (w * _FX * ph).sum()
            det = a11 * a22 - a12 * a12
            if det > 0:
                sy = (a22 * b1 - a12 * b2) / det / (-2 * np.pi)
                sx = (a11 * b2 - a12 * b1) / det / (-2 * np.pi)
                if abs(sy) < 1 and abs(sx) < 1:
                    dy, dx = dy + sy, dx + sx
            cen.append((y + B / 2 - 0.5, x + B / 2 - 0.5))
            U.append((dy, dx))
            Q.append(q)
    return np.array(cen), np.array(U), np.array(Q)


def fit_similarity(cen, U, Q, centre, qmin=0.4):
    """u(p) = t + (s I + r J)(p - centre), J = [[0, -1], [1, 0]]; robust. -> (t(2), s, r), inliers."""
    ok = Q > qmin
    if ok.sum() < 6:
        ok = Q >= np.sort(Q)[-min(len(Q), 6)]
    p = cen - centre
    sol = np.zeros(4)
    for _ in range(4):
        n = ok.sum()
        A = np.zeros((2 * n, 4))
        b = np.zeros(2 * n)
        A[:n, 0] = 1
        A[:n, 2] = p[ok, 0]
        A[:n, 3] = -p[ok, 1]
        b[:n] = U[ok, 0]
        A[n:, 1] = 1
        A[n:, 2] = p[ok, 1]
        A[n:, 3] = p[ok, 0]
        b[n:] = U[ok, 1]
        sol, *_ = np.linalg.lstsq(A, b, rcond=None)
        model = np.stack([sol[0] + sol[2] * p[:, 0] - sol[3] * p[:, 1], sol[1] + sol[2] * p[:, 1] + sol[3] * p[:, 0]], 1)
        res = np.hypot(*(U - model).T)
        med = np.median(res[ok])
        new = (Q > qmin) & (res < max(3 * med, 0.15))
        if new.sum() < 6 or (new == ok).all():
            break
        ok = new
    return sol, ok


def apply_model(sol, pts, centre):
    p = pts - centre
    return np.stack([sol[0] + sol[2] * p[:, 0] - sol[3] * p[:, 1], sol[1] + sol[2] * p[:, 1] + sol[3] * p[:, 0]], 1)


def to_matrix(sol):
    """u(p) = t + M (p - c) -> 3x3 homogeneous map p -> p - u (where b's content for a's site p sits)."""
    # a(p) ~ b(p - u(p)): source position in b for a's lattice site p is p - u(p)
    M = np.array([[1 - sol[2], sol[3], -sol[0]], [-sol[3], 1 - sol[2], -sol[1]], [0, 0, 1.0]])
    return M


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('out')
    ap.add_argument('--ref', type=int, default=None)
    ap.add_argument('--planes', default='')
    a = ap.parse_args()
    files = sorted(glob.glob(str(pathlib.Path(a.folder) / 'p*.npz')))
    lo, hi = (int(v) for v in a.planes.split(':')) if a.planes else (-10 ** 9, 10 ** 9)
    Z = []
    for f in files:
        pl = int(pathlib.Path(f).stem[1:])
        if lo <= pl <= hi:
            Z.append((pl, np.load(f)))
    planes = [p for p, _ in Z]
    ref = a.ref if a.ref is not None else planes[len(planes) // 2]
    ri = planes.index(ref)
    G = [0.5 * (z['Ga'] + z['Gb']) for _, z in Z]
    H, W = G[0].shape
    centre = np.array([(H - 1) / 2.0, (W - 1) / 2.0])
    # homogeneous coordinates relative to the crop centre
    C = np.array([[1, 0, -centre[0]], [0, 1, -centre[1]], [0, 0, 1.0]])
    Ci = np.linalg.inv(C)
    pair = []          # pair[k]: map from plane k's lattice to plane k+1's source position
    stats = []
    for k in range(len(Z) - 1):
        cen, U, Q = block_shifts(G[k], G[k + 1])
        sol, ok = fit_similarity(cen, U, Q, centre)
        res = U - apply_model(sol, cen, centre)
        pair.append(Ci @ to_matrix(sol) @ C)
        stats.append({'pair': (planes[k], planes[k + 1]), 't': sol[:2].tolist(), 'scale_ppm': float(sol[2] * 1e6), 'rot_urad': float(sol[3] * 1e6),
                      'inliers': int(ok.sum()), 'blocks': int(len(Q)), 'resid_rms': float(np.sqrt((res[ok] ** 2).sum(1).mean()))})
    # closure: direct k -> k+2 against the composition
    clos = []
    for k in range(0, len(Z) - 2, max(1, (len(Z) - 2) // 8)):
        cen, U, Q = block_shifts(G[k], G[k + 2])
        ok = Q > 0.4
        if ok.sum() < 6:
            continue
        comp = pair[k + 1] @ pair[k]
        pts = np.concatenate([cen, np.ones((len(cen), 1))], 1)
        src = (comp @ pts.T).T[:, :2]
        u_comp = cen - src
        clos.append(float(np.sqrt(((U - u_comp)[ok] ** 2).sum(1).mean())))
    # compose to the reference: T[k] maps a reference lattice site to plane k's source position
    T = [None] * len(Z)
    T[ri] = np.eye(3)
    for k in range(ri + 1, len(Z)):
        T[k] = pair[k - 1] @ T[k - 1]
    for k in range(ri - 1, -1, -1):
        T[k] = np.linalg.inv(pair[k]) @ T[k + 1]
    y0, x0, size = (int(v) for v in Z[0][1]['crop'])
    oy, ox = (int(v) for v in Z[0][1]['origin'])
    my, mx = y0 - oy, x0 - ox
    yy, xx = np.mgrid[my:my + size, mx:mx + size].astype(np.float64)
    pts = np.stack([yy.ravel(), xx.ravel(), np.ones(yy.size)])
    cube = np.zeros((len(Z), 4, size, size), np.float32)
    clip = np.zeros((len(Z), size, size), bool)
    for k, (pl, z) in enumerate(Z):
        src = T[k] @ pts
        coords = [src[0].reshape(size, size), src[1].reshape(size, size)]
        for ci, c in enumerate(CH):
            cube[k, ci] = ndimage.map_coordinates(z[c].astype(np.float64), coords, order=3, mode='reflect')
        clip[k] = ndimage.map_coordinates(ndimage.maximum_filter(z['clip'], 3).astype(np.float32), coords, order=1, mode='nearest') > 0.01
    # residual after registration, adjacent planes, on the registered green
    resid = []
    for k in range(len(Z) - 1):
        ga = 0.5 * (cube[k, 1] + cube[k, 2])
        gb = 0.5 * (cube[k + 1, 1] + cube[k + 1, 2])
        cen, U, Q = block_shifts(ga, gb)
        ok = Q > 0.4
        if ok.sum():
            resid.append(float(np.sqrt((U[ok] ** 2).sum(1).mean())))
    targets = np.array([float(z['target']) for _, z in Z])
    np.savez(a.out, cube=cube, clip=clip, targets=targets, planes=np.array(planes), ref=np.array(ref),
             transforms=np.array(T), crop=np.array([y0, x0, size]))
    print('planes', planes[0], '..', planes[-1], 'ref', ref, 'crop', (y0, x0, size))
    print('pair fits: median |t| %.3f px, scale ppm median %.1f (sd %.1f), rot urad sd %.1f, fit resid rms median %.3f px'
          % (np.median([np.hypot(*s['t']) for s in stats]), np.median([s['scale_ppm'] for s in stats]), np.std([s['scale_ppm'] for s in stats]),
             np.std([s['rot_urad'] for s in stats]), np.median([s['resid_rms'] for s in stats])))
    print('closure (k->k+2 direct against composed), rms px:', np.round(clos, 3))
    print('after registration, adjacent-plane block residual rms px: median %.3f, max %.3f' % (np.median(resid), np.max(resid)))


if __name__ == '__main__':
    main()
