"""One single shot in focus at each glint, each tile and each line, carried through the same restoration without a glint layer: what the arms are held against.
The planes are the kept window's own, as today joins them: no arm of round 2 is held against its own join.
    python -B shots.py <scarab|dragonfly>        writes fin/<subject>/{glints.npz, lines.npz}; goes on where it stopped
Glints: the review's 311 on the scarab; on the dragonfly its rule (reviews/qf-joinblack/glints.py: the brightest 3 x 3 px of each 64 px cell over all planes, over 8 times the lit middle, nothing brighter within 8 px). Tiles: its rule too (shape.py).
A line's plane is the one whose fine detail within 6 px goes best with the picture without the layer."""
import time

import cv2
from scipy import ndimage as nd

from fin import *
from mine import guard

guard(6)
name = sys.argv[1]
SITES = [tuple(s) for s in head(name)['sites']]
_, _, W, H = (2 * v for v in head(name)['rect'])
REV = pathlib.Path('G:/strehl-work/qf-review-joinblack')
here = OUT / name
b3 = lambda g: cv2.blur(np.ascontiguousarray(g), (3, 3))
g_ = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
K = 24
h_, v_ = H // K, W // K
cut = lambda a: a[:h_ * K, :v_ * K].reshape(h_, K, v_, K).mean((1, 3), dtype=np.float64)
cov = lambda a, b: cut(a * b) - cut(a) * cut(b)


def green(v):
    out = np.empty((H, W), '<f4')
    for p, (dx, dy, c) in zip(v, SITES):
        if c == 1:
            out[dy::2, dx::2] = p
    return out


def fine(a, floor=20.):
    b = g_(a, 2.5)
    return (g_(a, .7) - b) / (np.maximum(b, 0) + floor)


hp = lambda p, i, j: (lambda q: q - nd.gaussian_filter(q, 1.5))(p[i - 30:i + 31, j - 30:j + 31].astype(float))[24:37, 24:37]


def find():
    """Glints and tiles by the review's rules, over all planes."""
    whole = np.fromfile(KEPT[name] / 'whole.f32', '<f4').reshape(12, H // 2, W // 2)
    today = green(whole)
    e, lit = 200, np.median(today[today > 40])
    top, at = np.zeros((H, W), 'f4'), np.zeros((H, W), 'i2')
    best, r, own, last = np.full((h_, v_), -1e9), np.zeros((h_, v_)), np.zeros((h_, v_), int), None
    for q, v in planes(name):
        p = green(v)
        m = b3(p)
        k = m > top
        top[k], at[k] = m[k], q
        f = fine(p)
        va = cov(f, f)
        if last is not None:
            c = cov(f, last[0])
            m = c > best
            best[m], own[m], r[m] = c[m], q, (c / np.sqrt(np.maximum(va * last[1], 1e-20)))[m]
        last = f, va
    P = []
    for i in range(e, H - e - 63, 64):
        for j in range(e, W - e - 63, 64):
            a, b = np.unravel_index(top[i:i + 64, j:j + 64].argmax(), (64, 64))
            a, b = a + i, b + j
            if top[a, b] > 8 * lit and top[a, b] >= top[a - 8:a + 9, b - 8:b + 9].max():
                P.append((a, b, at[a, b]))
    near = cut((nd.distance_transform_edt(today <= 6000) < 24).astype('f4')) > .5
    ok = (r > .6) & (cut(today) > 40)
    ok[:8] = ok[-8:] = ok[:, :8] = ok[:, -8:] = False
    print(name, 'lit middle %.0f DN, glints %d, tiles near glints %d, elsewhere %d' % (lit, len(P), (ok & near).sum(), (ok & ~near).sum()), flush=True)
    return np.array(P), ok, near, own


if not (here / 'found.npz').exists():
    if name == 'scarab':
        T = np.load(REV / 'tiles-mend.npz')
        found = np.load(REV / 'glints-mend.npy'), T['ok'], T['near'], T['own']
    else:
        found = find()
    np.savez(here / 'found.npz', P=found[0], ok=found[1], near=found[2], own=found[3])
F = np.load(here / 'found.npz')
P, ok, near, own = (F[k] for k in ('P', 'ok', 'near', 'own'))
# On the scarab each shot's fine detail is kept, so that an arm made later needs no shot again.
arms = {} if name == 'scarab' else {a: fine(np.ascontiguousarray(arm(name, a)[..., 1]), 20 / 14848) for a in ARMS[name]}
va_ = {a: cov(f, f) for a, f in arms.items()}
lines, spots, rate = {}, {'lost glint': LOST[name]} | (LINES if name == 'dragonfly' else {}), {}
off = arm(name, 'today, layer off')[..., 1]
for q, v in planes(name):
    g = green(v)
    for word, (x, y) in spots.items():
        i, j = where(name, x, y)
        if word == 'lost glint':
            rate[word, q] = float(b3(g[i - 9:i + 10, j - 9:j + 10])[1:-1, 1:-1].max())
        else:
            d, o = hp(g, i, j), hp(off, i, j)
            rate[word, q] = float((d * o).sum() ** 2 / np.sqrt((d * d).sum() * (o * o).sum())) * (1 if (d * o).sum() > 0 else -1)
for word, at in spots.items():
    r = {q: v for (w, q), v in rate.items() if w == word}
    lines[word] = max(r, key=r.get)
    print(word, at, 'the plane in focus here:', lines[word], 'and next', sorted(r, key=r.get)[-4:-1], '|', cut_edge(name, *at), 'px from the nearest side of the window', flush=True)
part = here / 'part'
part.mkdir(exist_ok=True)
need = sorted(set(P[:, 2].tolist()) | set(np.unique(own[ok]).tolist()) | set(lines.values()))
todo = [q for q in need if not (part / ('%d.npz' % q)).exists()]
print(len(need), 'planes to restore,', len(todo), 'left', flush=True)
while todo:
    with render.held('shots-' + name, 14):
        start = time.monotonic()
        for q, v in planes(name, only=set(todo[:200])):
            if time.monotonic() - start > 600:
                break
            a, _ = finish(name, KEPT[name], OFF, light=v, tag='shot')
            f = fine(np.ascontiguousarray(a[..., 1]), 20 / 14848)
            va = cov(f, f)
            m = own == q
            got = {'fine': f.astype('<f2')} if name == 'scarab' else {}
            for k, (g, w) in {k: (arms[k], va_[k]) for k in arms}.items():
                c = cov(g, f)
                got['alike ' + k], got['size ' + k] = (c / np.sqrt(np.maximum(va * w, 1e-30)))[m], (c / np.maximum(va, 1e-30))[m]
            mine = np.flatnonzero(P[:, 2] == q)
            for word, l in lines.items():
                if l == q:
                    i, j = where(name, *spots[word])
                    got['line ' + word] = a[i - 75:i + 76, j - 75:j + 76]
            np.savez(part / ('%d.npz' % q), which=mine, cuts=np.array([a[i - 48:i + 48, j - 48:j + 48] for i, j, _ in P[mine]], '<f4'), **got)
            todo.remove(q)
    print(len(todo), 'left', flush=True)
print('peak %.2f GB' % guard.peak)
