"""Rules 2, 3, 4: every place that the limit changes, told by the shots; the draw; ground and legs.   python -B gains.py"""
from lib3 import *
from scipy import ndimage as nd
g = {a: green(a) for a in ARMS}; H, WW_ = g['C'].shape; out = {}
def places(a, b):
    d = b - a; m = (np.abs(d) > 1) & (np.abs(d) > .02 * np.maximum(a, 0)); lab, k = nd.label(cv2.dilate(m.astype('u1'), np.ones((7, 7)))); size = np.bincount(lab[m], minlength=k + 1); r = []
    for i, s in enumerate(nd.find_objects(lab), 1):
        if size[i] >= 8: q = lab[s] == i; q &= m[s]; yy, xx = np.nonzero(q); r.append((int(xx.mean()) + s[1].start, int(yy.mean()) + s[0].start, int(size[i]), float(d[s][q].sum()), i))
    return r, lab, m
def judge(P, lab, m, a, b):
    """Both judges for each place in a window: adds sharp shot, ring's shot, ratios, light of the four, brightest shot."""
    for k in WIN:
        x0, y0, w, h = frame(WIN[k]); T = [p for p in P if within(p[0], p[1], 48)[:1] == [k]]
        if not T: continue
        box = lambda p: np.s_[p[1] - 40:p[1] + 40, p[0] - 40:p[0] + 40]; yy, xx = np.indices((80, 80)) - 40; r = np.maximum(abs(yy), abs(xx)); mid, rim = r < 12, (r >= 24) & (r < 38); J = [dict(on=m[box(p)] & (lab[box(p)] == p[4]), near=(-1,), far=(-1,), top=np.zeros((80, 80), 'f4')) for p in T]
        for kk in range(182):
            q = plane(WIN[k], kk, (1,))[..., 0]
            for p, j in zip(T, J):
                c = q[p[1] - y0 - 40:p[1] - y0 + 40, p[0] - x0 - 40:p[0] - x0 + 40]; t = steady(c); e = (gb(t, 1.) - gb(t, 2.)) ** 2; np.maximum(j['top'], gb(c, 2.), out=j['top'])
                for w_, u in (('near', mid), ('far', rim)):
                    if e[u].mean() > j[w_][0]: j[w_] = (e[u].mean(), kk, c.copy())
        for p, j in zip(T, J):
            A, B, on = a[box(p)], b[box(p)], j['on']; rms = lambda v, c: float(np.sqrt(((steady(v) - steady(c))[on] ** 2).mean())); c1, c2 = j['near'][2], j['far'][2]; f = B * (1 + on)
            out[p[:2]] = dict(x=p[0], y=p[1], px=p[2], gain=p[3], window=k, near=j['near'][1], far=j['far'][1], r1=rms(B, c1) / max(rms(A, c1), 1e-6), r2=rms(B, c2) / max(rms(A, c2), 1e-6), f1=rms(f, c1) / max(rms(A, c1), 1e-6), a=float(A[on].mean()), b=float(B[on].mean()), s1=float(c1[on].mean()), s2=float(c2[on].mean()), top=float(j['top'][on].mean()))
def told(name, P, R):
    R = sorted(R, key=lambda r: -max(r['r1'], r['r2'])); n = lambda c: (sum(r[c] < .9 for r in R), sum(.9 <= r[c] <= 1.1 for r in R), sum(r[c] > 1.1 for r in R))
    print('%s: %d places of 8 px or more, %d of them in a window. By the sharp shot nearer/even/farther %s, by the ring\'s shot %s, must fail %s' % (name, len(P), len(R), n('r1'), n('r2'), n('f1')))
    S = [r for r in R if r['r1'] > 1.1 and r['r2'] > 1.1]; L = [r for r in R if r['b'] > 1.5 * max(r['s1'], r['s2']) + 10 and not r['a'] > 1.5 * max(r['s1'], r['s2']) + 10]; print('  farther by both: %d | over 1.5 times both shots and not before: %d %s | brighter than every shot %d' % (len(S), len(L), [(r['x'], r['y']) for r in L], sum(r['b'] > 1.25 * r['top'] + 10 for r in R)))
    for r in R[:16]: print('   %(x)d,%(y)d %(px)d px, %(window)s: %(r1).2f by shot %(near)d, %(r2).2f by shot %(far)d; light %(a).0f to %(b).0f, shots %(s1).0f and %(s2).0f, brightest %(top).0f' % r)
    return S
P, lab, m = places(g['K2'], g['K3']); judge(P, lab, m, g['K2'], g['K3']); R = list(out.values()); S = told('K3 over K2', P, R); rng = np.random.default_rng(1226); free = [r for r in R if fresh(r['x'], r['y'])]; L = {'suspect': S}
have = lambda: [(q['x'], q['y']) for v in L.values() for q in v]
L['largest gain'] = [r for r in sorted(free, key=lambda r: -r['gain']) if (r['x'], r['y']) not in have()][:12]; L['over its shot'] = [r for r in sorted(free, key=lambda r: -(r['b'] - r['s1']) * r['px']) if (r['x'], r['y']) not in have()][:6]
rest = [r for r in free if (r['x'], r['y']) not in have()]; L['by lot'] = [rest[i] for i in rng.permutation(len(rest))[:18]]
o = [dict(x=p[0], y=p[1], px=p[2], gain=p[3], window='') for p in P if not within(p[0], p[1], 48) and fresh(p[0], p[1])]; L['outside, largest'] = sorted(o, key=lambda r: -r['gain'])[:8]; rest = [r for r in o if r not in L['outside, largest']]; L['outside, by lot'] = [rest[i] for i in rng.permutation(len(rest))[:6]]
print('px changed %d; places %d, in a window %d, outside %d' % (m.sum(), len(P), len(R), len(o))); (O / 'all-places.json').write_text(json.dumps(R))
legs = [p[:4] for p in P if p[1] < 1500 or p[1] > 6700]; print('places on the legs (y under 1500 or over 6700):', legs)
soft = cv2.GaussianBlur(g['C'], (0, 0), 12)
for n, k in (('ground, under 10 DN', soft < 10), ('dark, under 16 DN', soft < 16)):
    for a in ('K2', 'C'): d = (g['K3'] - g[a])[k]; print('%s, %d px: K3 against %s: over 1 DN brighter %d, darker %d; over 2 DN brighter %d, darker %d; mean %.4f DN; largest %.1f and %.1f' % (n, k.sum(), a, (d > 1).sum(), (d < -1).sum(), (d > 2).sum(), (d < -2).sum(), d.mean(dtype='f8'), d.max(), d.min()))
for t in 'nb':
    v = {a: np.rot90(tifffile.memmap(Q / 'seen' / ('%s-%s.tiff' % (a, t)), mode='r')) for a in ARMS}
    for n, k in (('ground', soft < 10), ('dark', soft < 16)):
        for a in ('K2', 'C'): c = np.zeros(2, 'i8'); [c.__iadd__([((d := np.asarray(v['K3'][y:y + 512], 'i4').max(-1) - np.asarray(v[a][y:y + 512], 'i4').max(-1))[k[y:y + 512]] > 514).sum(), (d[k[y:y + 512]] < -514).sum()]) for y in range(0, 9504, 512)]; print('as shown, display %s, %s: K3 against %s: over 2 of 255 brighter %d px, darker %d' % (t, n, a, *c))
print('green of C blurred, 1, 10, 50 %% point of the picture: %s DN' % np.percentile(soft[::9, ::9], (1, 10, 50)).round(2)); del soft, lab, m
out = {}; P, lab, m = places(g['C'], g['K3']); print('K3 against C: %d places' % len(P)); T = sorted([p for p in P if p[2] >= 40 and within(p[0], p[1], 48)], key=lambda p: -abs(p[3]))[:260]; judge(T, lab, m, g['C'], g['K3']); R = list(out.values()); S = told('K3 over C, the 260 with the largest change', P, R)
L['over C'] = [r for r in sorted(R, key=lambda r: -(r['b'] - r['s1']) * r['px']) if fresh(r['x'], r['y']) and min(within(r['x'], r['y'], 48) != [], 1)][:12]; L['over C, farther'] = S[:10]; (O / 'look.json').write_text(json.dumps(L)); (O / 'over-C.json').write_text(json.dumps(R)); print({k: len(v) for k, v in L.items()})
