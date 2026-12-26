"""Weak and torn glints on the whole pictures, by the rules of the review of qf-pitcard (glints.py, scarab3/count.py), and how much of the picture changes as shown.   python -B counts.py harsh|crossed glints|shown"""
from lib import *
from scipy import ndimage as nd
c, what = sys.argv[1:3]; arms = have(c); g = lambda a: np.concatenate([np.asarray(master(c, a)[y:y + 512, :, 1], 'f4') for y in range(0, H, 512)])
def patches(p): lab, k = nd.label(p > .25); return lab, nd.find_objects(lab), np.bincount(lab.ravel(), minlength=k + 1)
def weak(P, p, q):
    lab, box, size = P; r = []
    for i, b in enumerate(box, 1):
        if 9 <= size[i] <= 2000: m = lab[b] == i; r.append((q[b][m].sum() / p[b][m].sum(), (b[1].start + b[1].stop) // 2, (b[0].start + b[0].stop) // 2, size[i], p[b][m].max() * DN, q[b][m].max() * DN))
    return np.array(r)
def torn(P, p, plant=False):
    lab, box, size = P; p = p.copy(); r = []
    if plant:
        for i, b in enumerate(box, 1):
            if 9 <= size[i] <= 2000 and i % 10 == 0: yx = np.argwhere(lab[b] == i); k = yx[len(yx) // 2] + [b[0].start, b[1].start]; p[k[0], k[1]:k[1] + 3] = 0
    hole = p < .35 * cv2.medianBlur(p, 5)
    for i, b in enumerate(box, 1):
        if 9 <= size[i] <= 2000: s = tuple(slice(max(t.start - 3, 0), t.stop + 3) for t in b); r.append(((hole[s] & nd.binary_dilation(lab[s] == i, iterations=2)).sum(), (b[1].start + b[1].stop) // 2, (b[0].start + b[0].stop) // 2, size[i]))
    return np.array(r)
T = {}; o = {}
for a in arms if what == 'glints' else ():
    p = g(a); P = patches(p); T[a] = torn(P, p); print('torn, %-11s: %d of %d glints with 3 holes or more' % (a, (T[a][:, 0] >= 3).sum(), len(T[a])), flush=True)
    if a == 'unset': t = torn(P, p, True); print('  must fail, 3 px taken from every tenth: %d' % (t[:, 0] >= 3).sum())
    for x, y in PAIRS[c]:
        if a != x or y not in arms: continue
        q = g(y); r = weak(P, p, q); w = r[r[:, 0] < .5]; b = r[r[:, 0] > 2]; o[f'{x}-{y}-weak'] = w[np.argsort(-w[:, 4])].tolist(); print('  glints of %s, light in %s: %d, middle %.3f, under half %d, over twice %d' % (x, y, len(r), np.median(r[:, 0]), len(w), len(b)), [tuple(int(v) for v in e[1:3]) for e in w[np.argsort(-w[:, 4])][:8]]); del q
        Q = g(y); PQ = patches(Q); r = weak(PQ, Q, p); print('  glints of %s, under half in %s: %d of %d' % (y, x, (r[:, 0] < .5).sum(), len(r)), flush=True); o[f'{y}-{x}-weak'] = r[r[:, 0] < .5].tolist(); del Q, PQ
    del p, P
at = lambda t: t[t[:, 0] >= 3][:, 1:3]
for x, y in PAIRS[c] if what == 'glints' else ():
    if {x, y} <= set(arms): new, gone = ([tuple(map(int, u)) for u in at(T[p]) if not len(at(T[q])) or np.hypot(*(at(T[q]) - u).T).min() > 15] for p, q in ((y, x), (x, y))); o[f'{x}-{y}-newly-torn'] = new; print('torn in %s and not in %s: %d %s; the other way %d' % (y, x, len(new), new[:10], len(gone)))
an = animal(c)
for x, y in PAIRS[c] if what == 'shown' else ():
    if {x, y} <= set(arms):
        n = np.zeros(3, 'i8')
        for r in range(0, H, 528): d = np.abs(lit(seen(f'{c}-{x}')[r:r + 528], 0).astype('i4') - lit(seen(f'{c}-{y}')[r:r + 528], 0)).max(-1)[an[r:r + 528]]; n += [len(d), (d > 5).sum(), (d > 20).sum()]
        print('as shown, %s against %s: of %d px of the animal, over 5 of 255: %.2f %%, over 20: %.3f %%' % (y, x, n[0], 100 * n[1] / n[0], 100 * n[2] / n[0]))
if o: (OUT / f'counts-{c}.json').write_text(json.dumps(o, default=float))
