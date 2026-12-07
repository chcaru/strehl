"""A numpy re-implementation of the in-focus solve's `solve_track` (align-infocus.rs), with an
optional time-law term, for the drift lane's experiments. Rotation is held at zero (the default).

Model (plane px, reference -> frame):  a_k = 1 + g_k,  b_k = s_k + w(t_k) - w(t_ref)
  w(t) = A exp(-t / tau) + v t   (A, v complex: x and y; t minutes from the journal's start)
Priors: second differences in normalised focus position on g (track model) and on s (not b),
widths PRIOR_SCALE and PRIOR_SHIFT as in the Rust; ridges on A and v.
Without the time law, s = b and this is the Rust solve.
"""
import csv
import json

import numpy as np
import scipy.sparse as sp

SHIFT_FLOOR = 0.03
HUBER = 2.0
PRIOR_SCALE = 3e-7
PRIOR_SHIFT = 0.03
POLY_DEGREE = 3


def load_tiles(path):
    with open(path, newline='') as f:
        r = csv.DictReader(f)
        cols = {k: [] for k in r.fieldnames}
        for row in r:
            for k in r.fieldnames:
                cols[k].append(row[k])
    out = {}
    for k, v in cols.items():
        out[k] = np.array(v, dtype=np.float64)
    for k in ('i', 'j', 'tx', 'ty', 'kept', 'scored'):
        out[k] = out[k].astype(np.int64)
    return out


def load_tracks(path):
    a = np.genfromtxt(path, delimiter=',', names=True)
    return a


def whitening(T, kappa):
    det = T['a11'] * T['a22'] - T['a12'] ** 2
    k2 = kappa * kappa * T['resid']
    fl = SHIFT_FLOOR ** 2
    c11 = k2 * T['a22'] / det + fl
    c12 = -k2 * T['a12'] / det
    c22 = k2 * T['a11'] / det + fl
    cd = c11 * c22 - c12 * c12
    ok = np.isfinite(cd) & (cd > 0)
    i11, i12, i22 = c22 / cd, -c12 / cd, c11 / cd
    u11 = np.sqrt(np.where(ok, i11, 1.0))
    u12 = i12 / u11
    u22 = np.sqrt(np.maximum(i22 - u12 * u12, 1e-30))
    return ok, u11, u12, u22


def normalised_positions(raw):
    raw = np.asarray(raw, dtype=np.float64)
    steps = np.abs(np.diff(raw))
    steps = steps[steps > 0]
    if len(steps) == 0:
        return np.arange(len(raw), dtype=np.float64)
    s = np.sort(steps)
    step = s[len(s) // 2]
    sign = 1.0 if raw[-1] >= raw[0] else -1.0
    return sign * (raw - raw[0]) / step


def cheb(m, u):
    a, b = np.ones_like(u), u
    if m == 0:
        return a
    for _ in range(2, m + 1):
        a, b = b, 2 * u * b - a
    return b


class Rows:
    def __init__(self, T, sel, kappa, inflate=None):
        ok, u11, u12, u22 = whitening(T, kappa)
        sel = sel & ok
        self.i = T['i'][sel]
        self.j = T['j'][sel]
        self.p = T['px'][sel] + 1j * T['py'][sel]
        self.d = T['dx'][sel] + 1j * T['dy'][sel]
        self.u11, self.u12, self.u22 = u11[sel], u12[sel], u22[sel]
        if inflate is not None:
            # weaken the evidence of chosen frames: whitening / factor on rows touching them
            f = np.ones(len(self.i))
            for k, fac in inflate.items():
                f[(self.i == k) | (self.j == k)] = 1.0 / fac
            self.u11, self.u12, self.u22 = self.u11 * f, self.u12 * f, self.u22 * f
        self.span = self.j - self.i


def solve(rows, n, ref, pos, model='track', law=None, iters=8):
    """law: None or dict(t=minutes per plane, tau=min, sigA=px, sigv=px/min). Returns dict of arrays."""
    t = normalised_positions(pos)
    nonref = [k for k in range(n) if k != ref]
    slot = {k: q for q, k in enumerate(nonref)}
    lo, hi = t.min(), t.max()
    u = 2 * (t - lo) / (hi - lo) - 1 if hi > lo else np.zeros(n)
    poly_cols = POLY_DEGREE if model == 'poly' else 0
    per = (1 if model == 'track' else 0) + 2
    base = poly_cols + per * (n - 1)
    nlaw = 4 if law is not None else 0
    cols = base + nlaw
    g = np.zeros(n)
    s = np.zeros(n, dtype=complex)
    th = np.zeros(2, dtype=complex)  # A, v
    poly = np.zeros(poly_cols)
    if law is not None and law.get('form') == 'delta':
        # departure from the position-smooth track = rate(t) * (t - t_hat): only frames out of
        # time order (retakes, pauses) carry it; rate(t) = v + E exp(-(on + t) / tau)
        tm = np.asarray(law['t'], dtype=np.float64)
        dl = np.asarray(law['delta'], dtype=np.float64)
        on = law.get('on', 0.0)
        phi = np.exp(-(on + tm) / law['tau']) * dl
        lin = dl.copy()
        phi = phi - phi[ref]
        lin = lin - lin[ref]
    elif law is not None:
        tm = np.asarray(law['t'], dtype=np.float64)
        phi = np.exp(-tm / law['tau']) - np.exp(-tm[ref] / law['tau'])
        lin = tm - tm[ref]
    else:
        phi = lin = np.zeros(n)

    def gcol(k):
        if model == 'track':
            return None if k == ref else poly_cols + per * slot[k]
        return None

    def scol(k):
        if k == ref:
            return None
        return poly_cols + per * slot[k] + (1 if model == 'track' else 0)

    gc = np.array([gcol(k) if gcol(k) is not None else -1 for k in range(n)])
    sc = np.array([scol(k) if scol(k) is not None else -1 for k in range(n)])
    cheb_d = np.array([[cheb(m, u[k]) - cheb(m, u[ref]) for m in range(1, POLY_DEGREE + 1)] for k in range(n)])

    def bvec():
        return s + th[0] * phi + th[1] * lin

    def gvec():
        if model == 'poly':
            return cheb_d @ poly
        return g

    R = len(rows.i)
    w = np.ones(R)
    for _ in range(iters):
        gg = gvec()
        b = bvec()
        ai = 1 + gg[rows.i]
        aj = 1 + gg[rows.j]
        q = (rows.p - b[rows.i]) / ai
        pred = aj * q + b[rows.j] - rows.p
        r = rows.d - pred
        # derivative list: (row index array, column array, complex value array)
        D = []
        if model == 'track':
            m = gc[rows.j] >= 0
            D.append((np.nonzero(m)[0], gc[rows.j][m], q[m]))
            m = gc[rows.i] >= 0
            D.append((np.nonzero(m)[0], gc[rows.i][m], (-(aj * q / ai))[m]))
        else:
            for mm in range(POLY_DEGREE):
                D.append((np.arange(R), np.full(R, mm), q * cheb_d[rows.j, mm] - (aj * q / ai) * cheb_d[rows.i, mm]))
        dbi = -(aj / ai)
        m = sc[rows.j] >= 0
        D.append((np.nonzero(m)[0], sc[rows.j][m], np.ones(m.sum(), dtype=complex)))
        D.append((np.nonzero(m)[0], sc[rows.j][m] + 1, np.full(m.sum(), 1j)))
        m = sc[rows.i] >= 0
        D.append((np.nonzero(m)[0], sc[rows.i][m], dbi[m]))
        D.append((np.nonzero(m)[0], sc[rows.i][m] + 1, 1j * dbi[m]))
        if law is not None:
            for c, f in ((0, phi), (2, lin)):
                v = f[rows.j] + dbi * f[rows.i]
                D.append((np.arange(R), np.full(R, base + c), v.astype(complex)))
                D.append((np.arange(R), np.full(R, base + c + 1), 1j * v))
        ri = np.concatenate([d[0] for d in D])
        ci = np.concatenate([d[1] for d in D])
        vv = np.concatenate([d[2] for d in D])
        sw = np.sqrt(w)
        # whitened rows: e1 = u11 re + u12 im ; e2 = u22 im
        v1 = (rows.u11[ri] * vv.real + rows.u12[ri] * vv.imag) * sw[ri]
        v2 = (rows.u22[ri] * vv.imag) * sw[ri]
        J = sp.coo_matrix((np.concatenate([v1, v2]), (np.concatenate([2 * ri, 2 * ri + 1]), np.concatenate([ci, ci]))),
                          shape=(2 * R, cols)).tocsr()
        e = np.empty(2 * R)
        e[0::2] = (rows.u11 * r.real + rows.u12 * r.imag) * sw
        e[1::2] = (rows.u22 * r.imag) * sw
        N = (J.T @ J).toarray()
        rhs = J.T @ e
        # priors
        def prior(colsk, vals, coefs, sigma):
            value = sum(c * v for c, v in zip(coefs, vals))
            ee = -value / sigma
            live = [(c, k / sigma) for c, k in zip(colsk, coefs) if c >= 0]
            for ca, va in live:
                rhs[ca] += va * ee
                for cb, vb in live:
                    N[ca, cb] += va * vb
        for k in range(1, n - 1):
            h0 = max(abs(t[k] - t[k - 1]), 1e-6)
            h1 = max(abs(t[k + 1] - t[k]), 1e-6)
            co = [2 / (h0 * (h0 + h1)), -2 / (h0 * h1), 2 / (h1 * (h0 + h1))]
            ks = [k - 1, k, k + 1]
            if model == 'track':
                prior([gc[q] for q in ks], [g[q] for q in ks], co, PRIOR_SCALE)
            prior([sc[q] for q in ks], [s[q].real for q in ks], co, PRIOR_SHIFT)
            prior([sc[q] + 1 if sc[q] >= 0 else -1 for q in ks], [s[q].imag for q in ks], co, PRIOR_SHIFT)
        if law is not None:
            for c, val, sig in ((0, th[0].real, law['sigA']), (1, th[0].imag, law['sigA']),
                                (2, th[1].real, law['sigv']), (3, th[1].imag, law['sigv'])):
                rhs[base + c] += -val / sig / sig
                N[base + c, base + c] += 1 / sig / sig
        N[np.diag_indices(cols)] += 1e-12
        delta = np.linalg.solve(N, rhs)
        if model == 'poly':
            poly += delta[:POLY_DEGREE]
        for k in range(n):
            if model == 'track' and gc[k] >= 0:
                g[k] += delta[gc[k]]
            if sc[k] >= 0:
                s[k] += delta[sc[k]] + 1j * delta[sc[k] + 1]
        if law is not None:
            th[0] += delta[base] + 1j * delta[base + 1]
            th[1] += delta[base + 2] + 1j * delta[base + 3]
        # Huber weights
        gg = gvec()
        b = bvec()
        ai = 1 + gg[rows.i]
        aj = 1 + gg[rows.j]
        q = (rows.p - b[rows.i]) / ai
        r = rows.d - (aj * q + b[rows.j] - rows.p)
        rn = np.hypot(rows.u11 * r.real + rows.u12 * r.imag, rows.u22 * r.imag)
        w = np.where(rn > HUBER, HUBER / np.maximum(rn, 1e-300), 1.0)
        if np.abs(delta).max() < 1e-9:
            break
    return {'g': gvec(), 'b': bvec(), 's': s, 'A': th[0], 'v': th[1]}


def census_per_frame(T, keep, g, b, n, spans=(1, 2, 4, 8)):
    """Held-out residual along each scored tile's best direction, per (frame, side) and per span."""
    sel = keep.astype(bool) & (T['scored'] == 1) & np.isin(T['j'] - T['i'], spans)
    i, j = T['i'][sel], T['j'][sel]
    p = T['px'][sel] + 1j * T['py'][sel]
    d = T['dx'][sel] + 1j * T['dy'][sel]
    ai, aj = 1 + g[i], 1 + g[j]
    q = (p - b[i]) / ai
    pred = aj * q + b[j] - p
    th = 0.5 * np.arctan2(2 * T['a12'][sel], T['a11'][sel] - T['a22'][sel])
    e = np.abs((d - pred).real * np.cos(th) + (d - pred).imag * np.sin(th))
    return i, j, j - i, e


def census_score(T, keep, g, b, n):
    i, j, span, e = census_per_frame(T, keep, g, b, n)
    vals = []
    for s_ in (1, 2, 4, 8):
        x = e[span == s_]
        if len(x):
            vals.append(0.5 * (np.quantile(x, 0.5, method='closest_observation') + np.quantile(x, 0.9, method='closest_observation')))
    return float(np.mean(vals)) if vals else float('inf')
