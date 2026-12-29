"""Planted losses and lies, on two finishes: python -B plants.py three | beetle. What do `fallen` and `nearer` name?

By my own rule and not the bench's a REAL light is a round top of the merge that two planes in a row show at .7 of its best height or more, and no plane ten away at half of it. A place
for a FALSE one is where no plane at all has a quarter of what I plant. All plants lie 60 px apart in one picture, in the merge and in the finished picture alike."""
import sys
from base import COL, OUT, high, light, load, np, root
which, N = sys.argv[1], 40
w, v, o, _ = load(which)
corner, (h, wide) = w.where(0, 0), w.shape
rng = np.random.default_rng(20261228)
rv, f = root(v), np.float32(o[..., :3]) / 257
hv, hf = high(rv), high(f)
import cv2
top = (hf >= cv2.dilate(hf, np.ones((3, 3), np.uint8))) & (hf > 16) & (hv > 1.5) & (f < 235)
top[:40] = top[-40:] = False
top[:, :40] = top[:, -40:] = False
# spots by lot: tops for the real ones, any place on the animal that is lit for the false ones
real = np.argwhere(top)
real = real[rng.permutation(len(real))[:600]]
lit = np.argwhere((f.max(2) > 40) & (f.max(2) < 200))
lit = lit[(lit > 40).all(1) & (lit < [h - 40, wide - 40]).all(1)]
lit = lit[rng.permutation(len(lit))[:1200]]
cache = OUT / f'stand-{which}.npz'
if cache.is_file():
    z = np.load(cache)
    a, b = z['a'], z['b']
else:
    n = len(w.numbers)
    a, b = np.zeros((600, n), np.float32), np.zeros((1200, n, 3), np.float32)
    for k in range(n):
        p = w.planes[k]
        for out, some in ((a, real), (b, lit)):
            for q, s in enumerate(some[:, :2]):
                t = high(root(p[s[0] - 8:s[0] + 9, s[1] - 8:s[1] + 9]))[7:10, 7:10].max((0, 1))
                out[q, k] = t[some[q, 2]] if out is a else t
    np.savez(cache, a=a, b=b)
best = a.argmax(1)
n = a.shape[1]
good = []
for q, k in enumerate(best):
    m = a[q, k]
    i, j, c = real[q]
    if 10 <= k < n - 10 and m > .7 * hv[i, j, c] and max(a[q, k - 1], a[q, k + 1]) > .7 * m and max(a[q, k - 10], a[q, k + 10]) < .5 * m:
        good.append(q)
taken, plants = [], []
free = lambda i, j: all(max(abs(i - s), abs(j - t)) >= 60 for s, t in taken)
nv, nf = rv.copy(), f.copy()
gi, gj = np.mgrid[-14:15, -14:15]
gr = np.hypot(gi, gj)
fade = np.clip((4 - gr) / 1.5, 0, 1)[..., None]
spot = np.exp(-gr ** 2 / 2 / 1.0 ** 2)


def put(kind, i, j, c):
    s = np.s_[i - 14:i + 15, j - 14:j + 15]
    only = np.zeros(3) if c is not None else np.ones(3)
    if c is not None:
        only[c] = 1
    for pic, h_ in ((nv, hv), (nf, hf)):
        p = pic[s]
        if kind.startswith('dim'):                                              # what stands over the ring goes down by so much
            ring = np.median(p[(gr > 2.8) & (gr < 5.6)], 0)
            p -= float(kind[4:]) * fade * np.maximum(p - ring, 0) * only
        elif kind == 'disc':                                                    # a disc of 10 px is blurred
            t = np.clip((10 - gr) / 2, 0, 1)[..., None]
            soft = cv2.GaussianBlur(pic[i - 24:i + 25, j - 24:j + 25], (0, 0), 3)[10:39, 10:39]
            p += t * (soft - p)
        else:                                                                   # a light that no plane has: 20 steps high in the finished picture, as much brighter in the merge
            u = 20. / .75
            if kind.startswith('two'):                                          # two px and no more, twice as strong: 2 px wide and 1 high
                p[14, 14:16] += (only * (2 * u if pic is nf else 2 * u * rv[i, j].mean() / max(f[i, j].mean(), 1))).astype(np.float32)
                continue
            p += (spot[..., None] * only * (u if pic is nf else u * rv[i, j].mean() / max(f[i, j].mean(), 1))).astype(np.float32)
    taken.append((i, j))
    plants.append((kind, i, j, c))


pool = iter(good)
for kind, many in (('dim .25', N), ('dim .5', N), ('dim .9', N), ('disc', N)):
    got = 0
    for q in pool:
        i, j, c = (int(t) for t in real[q])
        if free(i, j):
            put(kind, i, j, c if kind == 'dim .9' else None)
            got += 1
            if got == many:
                break
for kind, c in (('false grey', None), ('false red', 0), ('false green', 1), ('false blue', 2), ('two px grey', None), ('two px green', 1)):
    got = 0
    for q in range(1200):                                                       # the quarter of the planted height is asked in the colour that I plant
        i, j = (int(t) for t in lit[q])
        most = b[q].max(0)[c if c is not None else slice(None)].max()
        if free(i, j) and most < max(1.2, .25 * 27 * rv[i, j].mean() / max(f[i, j].mean(), 1) * .75) and hf[i - 3:i + 4, j - 3:j + 4].max() < 8:
            put(kind, i, j, c)
            got += 1
            if got == N // 2:
                break
print(which, 'real by my rule', len(good), 'of', len(real), '; planted', {k: sum(p[0] == k for p in plants) for k in dict.fromkeys(p[0] for p in plants)})
new, new_o = light(nv), np.uint16(np.clip(nf, 0, 255) * 257 + .5)
np.savez(OUT / f'planted-{which}.npz', kinds=[p[0] for p in plants], at=[(p[1], p[2], -1 if p[3] is None else p[3]) for p in plants])
from bench import fallen, nearer                                                # noqa: E402
x0, y0 = corner


def count(name, found):
    print(f'\n{name}: {found.counts}')
    hit = 0
    for kind in dict.fromkeys(p[0] for p in plants):
        says = {}
        for k, i, j, c in plants:
            if k != kind:
                continue
            r = 10 if kind == 'disc' else 2.9
            some = [p for p in found.all if np.hypot(p.x - x0 - j, p.y - y0 - i) <= r and (c is None or p.colour == COL[c])]
            say = {p.says for p in some}
            order = 'fell and is real', 'added and is false', 'fell and is blur', 'added and is real', 'the shots do not settle it'
            say = next((s for s in order if s in say), 'NOT NAMED')
            says[say] = says.get(say, 0) + 1
        print(f'  {kind:12s} {says}')


print('itself:', repr(fallen(v, v, shots=w))[:60], '|', repr(fallen(o, o, shots=w, merges=(v, v), corner=corner))[:60])
count('the merges', fallen(v, new, shots=w))
count('finished, with the merges', fallen(o, new_o, shots=w, merges=(v, new), corner=corner))
count('finished, without', fallen(o, new_o, shots=w, corner=corner))
count('the merges, the other way round: what fell is added, what was false is taken away', fallen(new, v, shots=w))
places = [(j + x0, i + y0, 16) for _, i, j, _ in plants]
t = nearer(v, new, places, shots=w)
print('\nnearer, the merges:', t.count, t.controls, 'blind', t.blind)
for kind in dict.fromkeys(p[0] for p in plants):
    says = {}
    for p, one in zip(plants, t.places):
        if p[0] == kind:
            says[one['answer'] + (': ' + one['why'][:28] if one.get('why') else '')] = says.get(one['answer'] + (': ' + one['why'][:28] if one.get('why') else ''), 0) + 1
    print(f'  {kind:12s} {says}')
t = nearer(new, v, places, shots=w)
print('nearer, the other way round, the plant mended:', t.count, t.controls, 'blind', t.blind)
for kind in dict.fromkeys(p[0] for p in plants):
    says = {}
    for p, one in zip(plants, t.places):
        if p[0] == kind:
            says[one['answer']] = says.get(one['answer'], 0) + 1
    print(f'  {kind:12s} {says}')
