"""Question 1. What writes the faults: the shorter exposure is made again from the long one's own light, clean, then with one thing at a time added.
    python -B cause.py"""
import copy

from mine import *

guard()
rng = np.random.default_rng(7)


def with_short(P, change, put=True):
    """Today's plane with the shorter exposure's codes changed by `change(group, colour index map)`; only sites with none of the four at the pin are judged, so the long light is known there."""
    Q = copy.copy(P)
    S = copy.copy(P.exp[1])
    c = change(P)
    S.colour = c
    if put:
        m = P.exp[1].put - P.exp[1].colour
        S.put = c + m * 0
    else:
        S.put = c
    Q.exp = [P.exp[0], S]
    Q.work()
    return Q


def clean(P):
    """The long exposure's light at the shorter one's photosites, in the shorter one's DN; clipped samples keep the shorter one's own."""
    L, S = P.exp
    (lx, ly), (sx, sy) = P.at
    dx, dy = np.median(lx - sx), np.median(ly - sy)
    h, w = L.top.shape
    y, x = np.mgrid[:h, :w].astype(float)
    X, Y = np.clip(x + dx, 2, w - 4), np.clip(y + dy, 2, h - 4)
    # By a linear pull of the four samples round it, so that this light itself cannot ring.
    out = np.stack([linear(L.put[c], X, Y) / P.ratio for c in range(3)])
    return np.where(most(L.top, X, Y, 0, 1) < PIN, out, S.put)


def linear(a, x, y):
    fx, fy = np.floor(x).astype(int), np.floor(y).astype(int)
    return sum(abs(1 - j - (y - fy)) * abs(1 - i - (x - fx)) * a[fy + j, fx + i] for j in (0, 1) for i in (0, 1))


def arms(P):
    base = clean(P)
    n = [1, 2, 1]                                                                # green is a mean of two samples
    shot = lambda v, c, read, light: v + sum(rng.normal(size=v.shape) * np.sqrt(READ2 * read + GAIN * light * np.maximum(v, 0)) for _ in range(n[c])) / n[c]
    step = lambda v, c: np.round(v) if c != 1 else np.round(v * 2) / 2
    yield 'the shorter exposure as it is', None
    yield 'clean light', lambda P: base
    yield 'whole steps only', lambda P: np.stack([step(base[c], c) for c in range(3)])
    yield 'light noise only', lambda P: np.stack([shot(base[c], c, 0, 1) for c in range(3)])
    yield 'read noise only', lambda P: np.stack([shot(base[c], c, 1, 0) for c in range(3)])
    yield 'all three', lambda P: np.stack([step(shot(base[c], c, 1, 1), c) for c in range(3)])


for f, k, _ in PLACES:
    P = Place(f, k)
    a, b = P.lineA(P.long)
    bad = a | b
    # The faults that stay without the shorter exposure.
    lx, ly = P.at[0]
    L = P.exp[0]
    near = P.each(lambda p, c: L.put[c][np.floor(ly[p] + .5).astype(int), np.floor(lx[p] + .5).astype(int)])
    lin = P.each(lambda p, c: sum((abs(1 - j - (ly[p] - np.floor(ly[p])))) * (abs(1 - i - (lx[p] - np.floor(lx[p])))) * L.put[c][np.floor(ly[p]).astype(int) + j, np.floor(lx[p]).astype(int) + i] for j in (0, 1) for i in (0, 1)))
    bare = P.each(lambda p, c: pull(L.colour[c], lx[p], ly[p]))
    print('%s: the long exposure alone has %d faults; own colour clipped in the sixteen at %d of them; the same sites by a pull without negative lobes %d, by the nearest sample %d, cubic but shifts not put right %d' % (
        f, bad.sum(), (P.sixteen_own >= PIN)[bad].sum(), (P.lineA(lin)[0] & bad).sum(), (P.lineA(near)[0] & bad).sum(), (P.lineA(bare)[0] & bad).sum()))
    print('      over whole place: linear %d, nearest %d, cubic with shifts left %d' % tuple(sum(x.sum() for x in P.lineA(v)) for v in (lin, near, bare)))
    for name, change in arms(P):
        for_ = P if change is None else with_short(P, change)
        x, y = for_.lineA(for_.today())
        if name in ('clean light', 'the shorter exposure as it is'):
            S, (sx, sy), w = for_.exp[1], P.at[1], ramp(P.window)
            flat = for_.long * (1 - w) + w * P.ratio * P.each(lambda p, c: linear(S.put[c], sx[p], sy[p]))
            print('   %-32s under %4d over %4d' % (name + ', linear pull', *[v.sum() for v in P.lineA(flat)]))
        dark = P.near & (P.long < 400) & (P.four < PIN) & (ramp(P.window) > 0)
        e = (for_.today() - P.long)[dark]
        print('   %-32s under %4d over %4d | %d dark sites near a clip: off the long light by %5.0f rms, mean %+5.0f; at 0: %4.1f %%' % (name, x.sum(), y.sum(), dark.sum(), np.sqrt((e ** 2).mean()), e.mean(), 100 * (for_.today()[dark] <= 0).mean()))
print('peak commit %.2f GB' % guard.peak)
