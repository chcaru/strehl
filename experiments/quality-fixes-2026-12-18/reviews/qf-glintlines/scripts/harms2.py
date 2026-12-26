"""Point B: my own harm search on today, today + guard, ring 8, ring 8 + guard. Two searches over each window, 256 px and more inside the cut edges:
LOST: under 0.4 of the fine structure that both the layer-off picture and the sharpest shots have (the search that found this afternoon's harms, unchanged but for the edge);
BACK: the layer-off picture's fine structure that NO shot has (a fault of the merge), 1.6 times the most of any shot, which the arm shows and today's layer (or ring 8) had taken away."""
import sys; from w import *; from arms import rec; from scipy import ndimage as nd
rt = lambda v: np.sqrt(np.clip(v[..., 1], 0, None)+2e-4)
hp = lambda r: nd.gaussian_filter(r, .7)-nd.gaussian_filter(r, 2.0)
pool = lambda q: np.sqrt(nd.uniform_filter(q*q, 9))
E = 300
def blobs(bad, w, least=60):
    lab, n = nd.label(nd.binary_closing(bad, iterations=3)); size = np.bincount(lab.ravel(), minlength=n+1)[1:]; big = np.flatnonzero(size >= least)+1
    if not len(big): return []
    loss = np.atleast_1d(nd.sum(w, lab, big)); c = nd.center_of_mass(lab > 0, lab, big); return sorted([(round(float(l), 1), int(x), int(y), int(size[b-1])) for l, (y, x), b in zip(loss, c, big)], reverse=True)
if __name__ == '__main__':
    out = {}
    for name in sys.argv[1:]:
        d = WIN[name]; h = head(d); o = G/'cols'/name; X, Y = corner(d); K = len(h['frames']); g = [i for i, s in enumerate(h['sites']) if s[2] == 1]; W, H = 2*h['rect'][2], 2*h['rect'][3]
        f = o/'most.npy'
        if not f.is_file():
            most = np.zeros((H, W), np.float32)
            for k in range(K):
                p = plane(d, h, k); r = np.empty((H, W), np.float32)
                for i in g: dx, dy, _ = h['sites'][i]; r[dy::2, dx::2] = p[i]
                most = np.maximum(most, pool(hp(np.sqrt(np.maximum(r, 0)/14848+2e-4))))
            np.save(f, up(most))
        most = np.load(f); L = rt(np.load(o/'layer-off.npy')); q0 = pool(hp(L)); e = np.zeros(L.shape, bool); e[E:-E, E:-E] = True; floor = np.percentile(q0[e], 50); ref = np.minimum(q0, most*1.2); P = {}
        for a in ('today', 'today+guard', 'ring-8', 'ring-8+guard'): v = rt(np.load(o/f'{a}.npy')); P[a] = (pool(hp(v)), nd.uniform_filter(np.abs(v-L), 9) > 1e-4, v)
        print(name, 'inside', int(e.sum()), 'px; scale: median of layer-off fine structure over the most of any shot', round(float(np.median(q0[e]/np.maximum(most[e], 1e-6))), 3), flush=True)
        for a, (q, ch, v) in P.items():
            bad = e & ch & (q < .4*ref) & (ref > 1.5*floor); b = blobs(bad, ref-q); out[f'{name}|{a}|lost'] = [t[1:] for t in b]; print(f'  LOST {a:14s} spots {len(b):3d}, pixels {int(bad.sum()):6d}, layer touches {ch[e].mean():.3f}', [(X+x, Y+y, n) for _, x, y, n in b[:14]], flush=True)
        for base in ('today', 'ring-8'):
            q, _, v = P[base]; qg, _, vg = P[base+'+guard']; no = most*1.6
            for t, bad, w in (('fine structure no shot has', e & (qg > no) & (qg > 1.5*q) & (qg > 1.5*floor), qg-q), ('light: with the guard over 1.25 of without', e & (nd.uniform_filter(np.maximum(vg-1.12*v, 0), 5) > .004), np.maximum(vg-v, 0))):
                b = blobs(bad, w, 30); out[f'{name}|{base}|{t[:5]}'] = [x[1:] for x in b]; print(f'  BACK {base}, {t}: spots {len(b)}, pixels {int(bad.sum())}', [(X+x, Y+y, n) for _, x, y, n in b[:14]], flush=True)
        (G/'cols/spots.json').write_text(json.dumps(out))
