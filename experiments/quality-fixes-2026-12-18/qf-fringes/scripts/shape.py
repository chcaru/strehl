"""qf-fringes: the shape of the leftover offsets. python -I shape.py <drift npy> <master npy> <red ppm, tx, ty applied> <blue ppm, tx, ty>
1. Radial and tangential parts of each patch's leftover (one shift and scale taken out), by radius, about the frame's centre
   and about the point where the lens's whole displacement is nought (leftover fit + correction applied).
2. The same leftovers against the plane a patch is sharpest in (green's detail in raw frames, planes 4, 8 ... 60, parabola).
3. Models scored on blocks of the picture left out, each beside a placebo that deals its extra values to other patches.
4. From the raw frames alone: the colour's scale as e0 + e1 z over the planes, with a bootstrap over patches."""
import sys, numpy as np
rng = np.random.default_rng(7); d = np.load(sys.argv[1]); t = np.load(sys.argv[2]); U = list(map(float, sys.argv[3:9])); PL = np.unique(d[:, 0]); C0 = np.array([4752., 3168.])


def lsq(A, v, c=.1):
    w = np.ones(len(v))
    for _ in range(15): h = np.linalg.lstsq(A * w[:, None], v * w, rcond=None)[0]; w = np.sqrt(1 / np.maximum(1, np.abs(v - A @ h) / c))
    return h


base = lambda p: np.r_[np.c_[p[:, 0], np.ones(len(p)), np.zeros(len(p))], np.c_[p[:, 1], np.zeros(len(p)), np.ones(len(p))]]
Z = {}
for k in {(r[1], r[2]) for r in d}: pass
S = {}
for r in d: S.setdefault((r[1], r[2]), {})[r[0]] = r[4]
for q, m in S.items():
    if len(m) < len(PL): continue
    v = np.array([m[k] for k in PL]); i = v.argmax()
    if v[i] < 1.5 * np.median(v): continue                       # no clear best plane
    z = PL[i]
    if 0 < i < len(PL) - 1: a, b, c = v[i - 1:i + 2]; z += 4 * .5 * (a - c) / (a - 2 * b + c)
    Z[q] = z
print('patches with a clear best plane: %d of %d' % (len(Z), len(S)))
t = t[t[:, 3] >= np.percentile(t[:, 3], 50)]
for c, k, (s, tx, ty) in ((4, 'red', U[:3]), (8, 'blue', U[3:])):
    q = t[t[:, c + 3] > 0]; p = (q[:, :2] - C0) / 1000; n = len(q); v = np.r_[q[:, c], q[:, c + 1]]; A = base(p); h = lsq(A, v); e = (v - A @ h).reshape(2, -1).T
    E, T = h[0] + s * 1e-3, h[1:] + [tx, ty]; fc = -T / E; print('\n%s: %d patches; the lens moves it %+.0f ppm about the point (%+.0f, %+.0f) px from the frame centre' % (k, n, E * 1e3, *fc * 1e3))
    for nm, cc in (('frame centre', np.zeros(2)), ('fitted centre', fc)):
        r = p - cc; R = np.hypot(*r.T); u = r / R[:, None]; rad = (e * u).sum(1); tan = e[:, 1] * u[:, 0] - e[:, 0] * u[:, 1]
        print('  about the %s: radial rms %.2f px, tangential rms %.2f px; by radius (px): ' % (nm, np.sqrt((rad ** 2).mean()), np.sqrt((tan ** 2).mean())) + '; '.join('%.0f-%.0f: %+.2f (middle half %+.2f to %+.2f), tangential %+.2f, n %d' % (a * 1e3, b * 1e3, *np.percentile(rad[g], [50, 25, 75]), np.median(tan[g]), g.sum()) for a, b in ((0, 1.5), (1.5, 2.5), (2.5, 3.2), (3.2, 4), (4, 6)) for g in [(R >= a) & (R < b)] if g.sum() > 3))
    z = np.array([Z.get((x, y), np.nan) for x, y in q[:, :2]]); g = np.isfinite(z)
    for lo, hi in ((0, 15), (15, 30), (30, 45), (45, 65)):
        w = g & (z >= lo) & (z < hi)
        if w.sum() > 4: r = p[w]; u = r / np.hypot(*r.T)[:, None]; print('  sharpest in planes %d-%d: n %d, leftover %.2f px median, radial %+.2f px median' % (lo, hi, w.sum(), np.median(np.hypot(*e[w].T)), np.median((e[w] * u).sum(1))))
    blk = (q[:, 0] // 1584).astype(int) + 6 * (q[:, 1] // 1584).astype(int)
    def cv(X, sel):
        vv = np.r_[q[sel, c], q[sel, c + 1]]; ff = np.r_[blk[sel], blk[sel]]; e = np.zeros(len(vv))
        for b in np.unique(blk[sel]): e[ff == b] = vv[ff == b] - X[ff == b] @ lsq(X[ff != b], vv[ff != b])
        m = len(vv) // 2; e = np.hypot(e[:m], e[m:]); return '%.2f / %.2f' % (np.median(e), np.percentile(e, 90)), np.median(e)
    r2 = (p ** 2).sum(1); g2 = lambda x, sel: np.r_[p[sel, 0] * x, p[sel, 1] * x][:, None]
    def show(nm, x, sel, both=False):
        m = sel.sum(); a = base(p[sel]); f = lambda x: np.c_[a, a * np.r_[x, x][:, None]] if both else np.c_[a, g2(x, sel)]; P = [cv(f(x[rng.permutation(m)]), sel)[1] for _ in range(20)]
        print('  %-52s %d patches, %s px (one shift and scale %s; placebo %.2f to %.2f)' % (nm, m, cv(f(x), sel)[0], cv(a, sel)[0], min(P), max(P)))
    al = np.ones(n, bool); show('left out: a radius-cubed term', r2, al); show('left out: a scale that moves with the plane', (z[g] - 32) / 28, g); show('left out: shift and scale that move with the plane', (z[g] - 32) / 28, g, True)
    b = base(p); X = np.c_[b, np.r_[r2, 0 * r2], np.r_[p[:, 0] * p[:, 1], 0 * r2], np.r_[p[:, 1] ** 2, 0 * r2], np.r_[0 * r2, r2], np.r_[0 * r2, p[:, 0] * p[:, 1]], np.r_[0 * r2, p[:, 1] ** 2]]; print('  left out: any quadratic warp (6 more numbers)         %d patches, %s px' % (n, cv(X, al)[0]))
    o = c + 1; r = d[(d[:, o + 3] > 0)]; P = (r[:, 1:3] - C0) / 1000; zz = (r[:, 0] - 32) / 28; vv = np.r_[r[:, o], r[:, o + 1]]; key = r[:, 1] * 1e5 + r[:, 2]; ks = np.unique(key)
    B = base(P); X = np.c_[B, np.r_[P[:, 0] * zz, P[:, 1] * zz]]; h = lsq(X, vv); bs = []
    ix = {x: np.where(key == x)[0] for x in ks}
    for _ in range(200): i = np.concatenate([ix[x] for x in rng.choice(ks, len(ks))]); j = np.r_[i, i + len(r)]; bs.append(lsq(X[j], vv[j])[[0, 3]])
    bs = np.array(bs) * 1e3; print('  raw frames: %d readings of %d patches in %d planes: scale %+.0f ppm at plane 32, moving by %+.0f ppm from plane 4 to 60 (95 %% of resamples %+.0f to %+.0f)' % (len(r), len(ks), len(PL), h[0] * 1e3, 2 * h[3] * 1e3, *np.percentile(2 * bs[:, 1], [2.5, 97.5])))
    print('  raw scale plane by plane (ppm, readings):', ' '.join('%d:%+.0f(%d)' % (k_, lsq(base(P[w]), np.r_[r[w, o], r[w, o + 1]])[0] * 1e3, w.sum()) for k_ in PL for w in [r[:, 0] == k_] if w.sum() >= 6))
