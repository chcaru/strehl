"""Round 4, step 1: the fold's choice of planes, copied in Python on a kept window, so that a rule can be tried before it is built.
What it copies: pooled evidence, floor, weight, the weighted base, the pull to the mean, the hull. What it leaves out: the lift of the site planes. Its picture is red, green (two sites' mean) and blue on the merge's grid, lying as the sensor does.
    python -B sim.py <subject> <name=rule> ...     a rule is a Python expression of ARMS' makers; writes sim-<name>.npy and the winner at each size"""
import json
import math
import pathlib
import sys

import cv2
import numpy as np

KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')
OUT = pathlib.Path('G:/strehl-work/qf-joinblack/round4')
READ2, GAIN = 1.7795560359954834, .40400001406669617                              # the injected model's, by a green site
BANDS, GATE, REF, TIMES, OVER, WIDE = 7, 2., 64., 6., 1.02, 7
P = [min(4 * 1.4 ** (BANDS - 1 - k), 8) for k in range(BANDS)]
LEVELS = [2. ** (k + 1) - 1 for k in range(BANDS)]
down = lambda a: cv2.pyrDown(a, borderType=cv2.BORDER_REFLECT_101)
TAP = np.array([1, 4, 6, 4, 1], 'f4') / 16
smooth = lambda a: cv2.sepFilter2D(a, -1, TAP, TAP, borderType=cv2.BORDER_REPLICATE)
own = lambda l: .5 * (READ2 + GAIN * np.maximum(l, 0))


def head(name):
    return json.loads((KEPT / name / 'window.json').read_bytes())


def where(h, x, y):
    X, Y, _, _ = (2 * v for v in h['rect'])
    return (x - Y) // 2, (2 * h['grid'][0] - 1 - y - X) // 2


def planes(name, blocks=(0, 1, 2, 3, 12)):
    h = head(name)
    _, _, W, H = h['rect']
    n = W * H
    with open(KEPT / name / 'planes.bin', 'rb') as f:
        for fr in h['frames']:
            out = []
            for b in blocks:
                at, listed, _ = fr['blocks'][b]
                f.seek(at)
                if listed > n:
                    v = np.frombuffer(f.read(4 * n), '<f4').copy()
                else:
                    raw = f.read(2 * n + 8 * listed)
                    v = np.frombuffer(raw, '<u2', n).astype('f4')
                    v[np.frombuffer(raw, '<u4', listed, 2 * n)] = np.frombuffer(raw, '<f4', listed, 2 * n + 4 * listed)
                out.append(v.reshape(H, W))
            yield fr['plane'], fr['beta'], out


def gaussian(a, n):
    g = [a]
    for _ in range(n):
        g.append(down(g[-1]))
    return g


def bands(a):
    g = gaussian(a, BANDS)
    return [g[k] - cv2.pyrUp(g[k + 1], dstsize=g[k].shape[::-1]) for k in range(BANDS)] + [g[-1]]


_V = []


def gains(beta):
    """The file has a plane's measured noise share for the four finest sizes; the rest follow the operators."""
    if not _V:
        r = np.random.default_rng(1).standard_normal((4096, 4096)).astype('f4')
        _V.extend(float((x ** 2).mean()) for x in bands(r)[:BANDS])
    return list(beta) + _V[len(beta):]


FREE = {}


class Fields:
    """What a rule may read at one size: e the detail's energy, own the plane's own noise there, more what a shorter exposure adds, beta."""


def today(f, k, n, s):
    return (2 * n if k else 0) + f.e / (f.beta * (f.own + f.more))


def rule(f, k, n, s):
    return (2 * n if k else 0) + np.maximum(f.e - TIMES * f.beta * f.more, 0) / (f.beta * f.own)


def cap(c, start=1):
    """In filled light a size adds at most c times what the finer sizes of the same plane show; never less than today."""
    def go(f, k, n, s):
        full = np.maximum(f.e - TIMES * f.beta * f.more, 0) / (f.beta * f.own)
        if k < start:
            return (2 * n if k else 0) + full
        part = f.more / (f.own + f.more)
        held = np.maximum(np.minimum(full, c * n), f.e / (f.beta * (f.own + f.more)))
        return 2 * n + (1 - part) * full + part * held
    return go


def share(x):
    """The rule, but a share x of the extra noise stays in the noise a plane is held against."""
    def go(f, k, n, s):
        return (2 * n if k else 0) + np.maximum(f.e - (1 - x) * TIMES * f.beta * f.more, 0) / (f.beta * (f.own + x * f.more))
    return go


def even(f, k, n, s):
    """The rule, but the noise is smoothed as the detail's energy is, where a shorter exposure fills: a dark px beside a filled glint is not held against its own small noise."""
    part = f.more / (f.own + f.more)
    o = (1 - part) * f.own + part * np.maximum(smooth(f.own), f.own)
    return (2 * n if k else 0) + np.maximum(f.e - TIMES * f.beta * f.more, 0) / (f.beta * o)


def finest(t):
    """The first idea with the finest size alone (the review of `qf-glintrule`): a filled sample keeps today's noise from size 1 on, but for the share of its place where the finest detail is over t times its true noise."""
    def go(f, k, n, s):
        s['g'] = (f.e > t * f.beta * (f.own + f.more)).astype('f4') if k == 0 else down(s['g'])
        full = lambda g: np.maximum(f.e - g * TIMES * f.beta * f.more, 0) / (f.beta * (f.own + (1 - g) * f.more))
        return full(1) if k == 0 else 2 * n + full(s['g'])
    return go


def room(go, times, start=2, stop=BANDS):
    """The same rule with its weights measured from a reference `times` higher at the sizes from `start` on, so that strong detail stays under the weights' ceiling."""
    def with_room(*a):
        return go(*a)
    with_room.room = lambda k: times if start <= k < stop else 1
    return with_room


def ramp(x, lo, hi):
    return np.clip(np.log(np.maximum(x, 1e-9) / lo) / math.log(hi / lo), 0, 1)


def frame(light, var):
    l = .5 * (light[1] + light[2])
    o = own(l)
    q = var / o
    more = np.where(q > OVER, var - o, 0).astype('f4')
    return l, (var - more).astype('f4'), more


def fold(name, arms, picture=True, look=None):
    h = head(name)
    st, fr, lo, hi = {}, 0, None, None
    for q, beta, v in planes(name):
        beta = gains(beta)
        l, o, m = frame(v, v[4])
        L, O, M = bands(l), gaussian(o, BANDS), gaussian(m, BANDS)
        c3 = (v[0], l, v[3]) if picture else (l,)
        C = [L if c is l else bands(c) for c in c3]
        lo = [c.copy() for c in c3] if lo is None else [np.minimum(a, c) for a, c in zip(lo, c3)]
        hi = [c.copy() for c in c3] if hi is None else [np.maximum(a, c) for a, c in zip(hi, c3)]
        F = []
        for k in range(BANDS):
            f = Fields()
            f.e, f.own, f.more, f.beta = smooth(L[k] * L[k]), O[k], M[k], beta[k]
            F.append(f)
        for a, go in arms.items():
            if a not in st:
                st[a] = [dict(num=[np.zeros(L[k].shape, 'f8') for _ in C], sum=[np.zeros(L[k].shape, 'f4') for _ in C], den=np.zeros(L[k].shape, 'f8'), top=np.zeros(L[k].shape, 'f4'), won=np.full(L[k].shape, -1, 'i4'),
                              zm=np.zeros(L[k].shape, 'f4'), zs=np.zeros(L[k].shape, 'f4'), ls=np.zeros(L[k].shape, 'f4'), es=np.zeros(L[k].shape, 'f4')) for k in range(BANDS + 1)]
            ev, s, evs = None, {}, []
            for k in range(BANDS):
                n = down(ev) if k else None
                ev = go(F[k], k, n, s).astype('f4')
                evs.append(ev)
                r = np.maximum(ev / LEVELS[k] - GATE, 0) / GATE / (REF * getattr(go, 'room', lambda k: 1)(k))
                w = np.where(r > 0, np.exp(np.clip(P[k] * np.log(np.maximum(r, 1e-30).astype('f8')), -60, 80)), 0).astype('f8')
                z = ev - (2 * n if k else 0)
                t = st[a][k]
                np.maximum(t['zm'], z, out=t['zm'])
                t['zs'] += z
                t['ls'] += L[k]
                t['es'] += F[k].e
                add(t, w, [c[k] for c in C], q)
            add(st[a][BANDS], down(w), [c[BANDS] for c in C], q)
            if look:
                look(q, a, evs, F, L)
        fr += 1
    out = {}
    for a, t in st.items():
        planes_ = []
        for c in range(len(t[0]['num'])):
            x = None
            for k in range(BANDS, -1, -1):
                u = t[k]
                mean = u['sum'][c] / fr
                y = np.where(u['den'] > 0, u['num'][c] / np.where(u['den'] > 0, u['den'], 1), mean).astype('f4')
                if k < BANDS:
                    b = blend(u, h['thresholds'][k], fr)
                    y = b * y + (1 - b) * mean
                x = y if x is None else cv2.pyrUp(x, dstsize=y.shape[::-1]) + y
            if c == len(t[0]['num']) // 2:
                FREE[a] = x - lo[c]                                               # green before the hull, over the least of the planes
            planes_.append(np.clip(x, lo[c], hi[c]).astype('f4'))
        out[a] = np.stack(planes_, -1), [u['won'] for u in t]
    return out


def add(t, w, C, q):
    for n, s, c in zip(t['num'], t['sum'], C):
        n += w * c
        s += c
    t['den'] += w
    up = w > t['top']
    t['top'][up] = w[up]
    t['won'][up] = q


def blend(u, t, n):
    rest = np.maximum(u['zs'] - u['zm'], 0) / (n - 1)
    ok = rest > 0
    r = np.where(ok, rest, 1)
    dom = np.maximum(ramp(u['zm'] / r, *t['dominance']), np.clip(np.log2(np.maximum(r / 2, 1e-9)), 0, 1))
    dom = np.where(ok, dom, 1)
    l2 = u['ls'] ** 2
    e = np.maximum(u['es'], 1e-9)
    co = ramp(smooth(l2) / e, *t['coherence'])
    k = 2 * WIDE + 1
    wide = ramp(cv2.blur(l2, (k, k)) / np.maximum(cv2.blur(u['es'], (k, k)), 1e-9), *t['wide'])
    return np.maximum(np.maximum(dom, co), wide).astype('f4')


if __name__ == '__main__':
    name = sys.argv[1]
    arms = {a: eval(r) for a, r in (p.split('=', 1) for p in sys.argv[2:])}
    for a, (v, won) in fold(name, arms).items():
        np.save(OUT / ('%s-%s.npy' % (name, a)), v)
        np.savez(OUT / ('%s-%s-won.npz' % (name, a)), *won)
        if a == 'today':
            _, _, W, H = head(name)['rect']
            w = np.memmap(KEPT / name / 'whole.f32', '<f4', 'r', shape=(12, H, W))
            for c, t in enumerate((w[0], .5 * (w[1] + w[2]), w[3])):
                d = (v[..., c] - t)[150:-150, 150:-150]
                print(name, 'copy against the engine, colour', c, 'median light %.1f, off by: median %.2f, 90 %% %.2f, 99 %% %.2f' % (np.median(t), *np.percentile(np.abs(d), [50, 90, 99])), flush=True)
