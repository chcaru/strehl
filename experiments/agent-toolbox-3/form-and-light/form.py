"""form: from the engine's depth page to a surface (a Fit), and what follows from a surface.

form(name)         height z in cells of 16 master px, facing n (x right, y down, z to the lens), member mask, trust 0..1
gather(v, n, w)    a picture gathered by facing: the ball (what this animal shows for each way a place can face)
spread(ball, n)    the ball laid back on the animal
reach(z, d)        how far each place can see along direction d before the animal itself is in the way: 0 shut, 1 open
shelter(z)         the mean of reach over the sky

The solve: data term weighted by the peak's contrast, against second differences (a thin plate), both reweighted (Geman-McClure), so that a wrong cell is dropped and
a crease (leg over body) is allowed. Only cells of the animal are unknowns: nothing is smoothed over the outline."""
import json
import os

import numpy as np
import scipy.sparse as sp
from scipy import ndimage as nd
from scipy.sparse.linalg import cg, splu

from kit import DATA, cv2

# cells of height a plane. st: disc growth 1.75 px a plane over NA 0.059 over 16 (round 2, discs.py). The others: ASSUMED from the discs of the hunt (about 0.8 px a plane).
SCALE = dict(st=1.85, ggs=1.0, gs=1.0, gw=.9, p1=1.85, dfly=1.0)


def pages(name):
    r = json.load(open(f'{DATA}/{name}.json'))['rot']
    d = np.load(f'{DATA}/{name}-d.npy').astype(np.float64)
    return np.rot90(d[0], r).copy(), np.rot90(d[1], r).copy()


def member(c, least=6.0, close=5, hole=400, crumb=150):
    """The animal: cells with a real peak of focus, closed over small gaps, without loose crumbs."""
    m = nd.gaussian_filter(np.minimum(c, 30), .7) > least
    m = nd.binary_closing(np.pad(m, 12, mode='edge'), nd.iterate_structure(nd.generate_binary_structure(2, 1), close))[12:-12, 12:-12]
    lab, n = nd.label(~m)
    a = nd.sum(~m, lab, range(1, n + 1))
    edge = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    for i, v in enumerate(a, 1):
        if v < hole and i not in edge:
            m |= lab == i
    lab, n = nd.label(m)
    a = nd.sum(m, lab, range(1, n + 1))
    return np.isin(lab, 1 + np.flatnonzero(a > crumb))


def rows(m, part):
    """The bends: second differences along x, along y and across, only where all their cells belong to one part of the animal."""
    k = -np.ones(m.shape, int)
    k[m] = np.arange(m.sum())
    out = []
    for st in ([(0, 0, -2), (0, 1, 1), (0, -1, 1)], [(0, 0, -2), (1, 0, 1), (-1, 0, 1)], [(0, 0, 1), (0, 1, -1), (1, 0, -1), (1, 1, 1)]):
        ok = m.copy()
        for dy, dx, _ in st:
            ok &= np.roll(m, (-dy, -dx), (0, 1)) & (np.roll(part, (-dy, -dx), (0, 1)) == part)
        ok[[0, -1]] = 0
        ok[:, [0, -1]] = 0
        y, x = np.nonzero(ok)
        f = 2 ** .5 if len(st) == 4 else 1
        out.append(sp.csr_matrix((np.concatenate([np.full(len(y), v * f) for *_, v in st]), (np.tile(np.arange(len(y)), len(st)), np.concatenate([k[y + a, x + b] for a, b, _ in st]))),
                                 (len(y), m.sum())))
    return sp.vstack(out).tocsr()


def solve(z, w, m, lam=6.0, tau=1.5, kink=.6, rounds=6, part=None):
    """Thin plate on the cells of m. lam: stiffness; tau: a cell further than this (cells of height) from the surface loses its vote; kink: a bend above this is let through;
    part: a number for each cell; the surface may break where it changes (a seam that somebody drew). Solved on cells twice as large first, then by conjugate gradients."""
    part = np.zeros(m.shape, int) if part is None else part
    w = w + 1e-4
    x0 = None
    if m.sum() > 12000:
        h, v = m.shape[0] // 2, m.shape[1] // 2
        half = lambda a: a[:2 * h, :2 * v].reshape(h, 2, v, 2).sum((1, 3))      # noqa: E731
        ww, mc = half(w * m), half(m * 1) >= 1
        c, _ = solve(half(z * w * m) / np.maximum(ww, 1e-9), ww / 4, mc, lam / 4, tau, kink * 4, rounds, part[:2 * h:2, :2 * v:2])
        x0 = up(c, m.shape, mc)[m].astype(float)
        if lam > 12:      # a stiff surface needs no fine cells: this is the answer
            o = np.zeros(m.shape)
            o[m] = x0
            return o, w * m
    D, d, w0 = rows(m, part), z[m], w[m]
    s, r, u = w0.copy(), np.ones(D.shape[0]), x0
    if x0 is not None:
        s = w0 / (1 + ((x0 - d) / tau) ** 2) ** 2
        r = 1 / (1 + (D @ x0 / kink) ** 2) ** 2
        rounds = 2
    for t in range(rounds):
        T = tau * 2 ** max(0, 3 - t) if x0 is None else tau      # loose first, so that the first rounds do not throw away a whole leg
        A = (sp.diags(s) + lam ** 2 * D.T @ sp.diags(r) @ D).tocsr()
        if x0 is None:
            u = splu(A.tocsc(), permc_spec='MMD_AT_PLUS_A', options=dict(SymmetricMode=True)).solve(s * d)
        else:
            u, _ = cg(A, s * d, x0=u, rtol=1e-5, maxiter=400, M=sp.diags(1 / A.diagonal()))
        s = w0 / (1 + ((u - d) / T) ** 2) ** 2
        r = 1 / (1 + (D @ u / kink) ** 2) ** 2
    o, q = np.zeros(m.shape), np.zeros(m.shape)
    o[m], q[m] = u, s
    return o, q


def holes(z, m, size=17, least=3.0):
    """Cells of a false pit or a false bump: lower (higher) than everything round them within the animal. The outline side stays open, so a leg is no pit."""
    k = np.hypot(*np.mgrid[-(size // 2):size // 2 + 1, -(size // 2):size // 2 + 1]) <= size / 2
    lo, hi = np.where(m, z, -1e4), np.where(m, z, 1e4)
    med = nd.median_filter(z, 5)
    pit = nd.grey_closing(np.where(m, med, -1e4), footprint=k) - lo > least
    bump = hi - nd.grey_opening(np.where(m, med, 1e4), footprint=k) > least
    return nd.binary_dilation((pit | bump) & m, iterations=2) & m


def slopes(z, m, part=None):
    """One-sided where the animal ends, so that an outline does not fake a slope."""
    g = []
    for ax in (1, 0):
        a, b = np.roll(z, -1, ax) - z, z - np.roll(z, 1, ax)
        oa, ob = m & np.roll(m, -1, ax), m & np.roll(m, 1, ax)
        if part is not None:
            oa, ob = oa & (np.roll(part, -1, ax) == part), ob & (np.roll(part, 1, ax) == part)
        g.append(np.where(oa & ob, (a + b) / 2, np.where(oa, a, np.where(ob, b, 0))))
    n = np.stack([-g[0], -g[1], np.ones(z.shape)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def fill(a, m):
    """Values of the animal carried a little past its outline, for upsampling without a rim."""
    i = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    return a[tuple(i)]


SEAM = dict(st=([60, 100, 140, 180, 208, 236, 280, 320, 350], [258, 250, 247, 254, 268, 253, 247, 249, 256]))      # col, row in cells, by hand


def form(name, lam=6.0, scale=None, seam=False, **kw):
    z, c = pages(name)
    m = member(c, **{k: kw.pop(k) for k in list(kw) if k in ('least', 'close', 'hole', 'crumb')})
    scale = scale or SCALE[name]
    f = f'{DATA}/{name}-form-{lam:g}-{scale:g}-{"seam" if seam else ""}{"-".join(f"{k}{v}" for k, v in sorted(kw.items()))}.npz'
    if os.path.exists(f):
        return dict(np.load(f))
    bad = holes(z * scale, m)
    part = (np.mgrid[:m.shape[0], :m.shape[1]][0] > np.interp(np.arange(m.shape[1]), *SEAM[name])[None]).astype(int) if seam else None
    w = c / (c + 12) * ~bad
    s, trust = solve(z * scale, w, m, lam, part=part, **kw)
    o = dict(z=s, n=slopes(s, m, part), m=m, trust=trust, part=np.zeros(m.shape, int) if part is None else part, raw=z * scale, c=c, bad=bad)
    np.savez(f, **o)
    return o


def up(a, shape, m=None):
    """A field of cells at the picture's size (cubic; past the outline the nearest value of the animal)."""
    a = np.asarray(fill(a, m) if m is not None else a, np.float32)
    f = shape[0] / a.shape[0]
    y, x = np.mgrid[:shape[0], :shape[1]].astype(np.float32)
    return cv2.remap(a, (x + .5) / f - .5, (y + .5) / f - .5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


N = 96      # the ball is N x N over facing x, y in -1..1


def gather(v, n, w, blur=2.5):
    """Mean of v by facing. v: (..., k) or (...), w: weights. Returns the ball and how much of the animal faces each way."""
    v = v[..., None] if v.ndim == n.ndim - 1 else v
    x, y = [((n[..., i].ravel() + 1) / 2 * (N - 1)) for i in (0, 1)]
    q = w.ravel() > 0
    x, y, ww, vv = x[q], y[q], w.ravel()[q], v.reshape(-1, v.shape[-1])[q]
    ix, iy = np.rint(x).astype(int), np.rint(y).astype(int)
    f = lambda a: nd.gaussian_filter(np.bincount(iy * N + ix, a, N * N).reshape(N, N), blur)      # noqa: E731
    d = f(ww)
    return np.stack([f(ww * vv[:, i]) / np.maximum(d, 1e-9) for i in range(vv.shape[1])], -1), d


def spread(ball, n):
    q = ((n[..., :2] + 1) / 2 * (N - 1)).astype(np.float32)
    o = cv2.remap(ball.astype(np.float32), q[..., 0], q[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return o


def facings():
    """The facing of every place of the ball (nan outside)."""
    y, x = np.mgrid[-1:1:N * 1j, -1:1:N * 1j]
    z = np.sqrt(np.maximum(1 - x * x - y * y, 0))
    return np.stack([x, y, z], -1), x * x + y * y < 1


def way(zenith, azimuth):
    """A direction: zenith from the lens axis, azimuth counter-clockwise from the right of the picture, degrees."""
    a, b = np.radians(zenith), np.radians(azimuth)
    return np.array([np.sin(a) * np.cos(b), -np.sin(a) * np.sin(b), np.cos(a)])


def reach(z, m, d, soft=.08, far=220, ground=None):
    """1 where nothing stands between the place and a far lamp in direction d; soft: the lamp's size as a slope. Marches the height field."""
    h = np.hypot(d[0], d[1])
    if h < 1e-6:
        return np.ones(z.shape)
    ux, uy, t = d[0] / h, d[1] / h, d[2] / h
    f = np.where(m, z, -1e3 if ground is None else ground).astype(np.float32)
    yy, xx = np.mgrid[:z.shape[0], :z.shape[1]].astype(np.float32)
    worst = np.full(z.shape, -1e3, np.float32)
    s = 1.5
    while s < far:
        q = cv2.remap(f, xx + np.float32(ux * s), yy + np.float32(uy * s), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=-1e3)
        worst = np.maximum(worst, (q - f) / s)
        s += max(1.0, .03 * s)      # wider steps jump over a feeler and leave stripes
    return np.clip((t - worst) / soft + .5, 0, 1)


def shelter(z, m, rings=(20, 40, 60, 75), around=12):
    """Open share of the sky, weighted as a matte place feels it."""
    a = w = 0
    for r in rings:
        for k in range(around):
            v = np.cos(np.radians(r)) * np.sin(np.radians(r))
            a = a + v * reach(z, m, way(r, 360 / around * k), soft=.25)
            w += v
    return a / w
