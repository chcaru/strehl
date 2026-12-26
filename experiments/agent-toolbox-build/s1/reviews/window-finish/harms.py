"""Point D, last part: harm that no column shows. Ring and radius 8 against the same merge without a layer, over the whole of each window:
where it holds under 0.4 of the fine structure (green, roots, pooled over 9 px) that BOTH the layer-off picture and the sharpest shots have."""
import sys; from w import *; from scipy import ndimage as nd; import cv2
rt = lambda v: np.sqrt(np.clip(v[..., 1], 0, None)+2e-4)
hp = lambda r: nd.gaussian_filter(r, .7)-nd.gaussian_filter(r, 2.0)
pool = lambda q: np.sqrt(nd.uniform_filter(q*q, 9))
for name in sys.argv[1:]:
    d = WIN[name]; h = head(d); rf = REC(name) if name != 'beetle' else G/'out/beetle-finish.json'; o = G/'cols'/name; o.mkdir(exist_ok=True); X, Y = corner(d)
    M = {'today': {}} if name == 'dragonfly' else {'today': {}, 'cure': CURE}
    def get(tag, sets):
        f = o/f'h-{tag}.npy'
        if not f.is_file(): a, _, _ = finish(d, f'h-{name}', sets, rf); np.save(f, up(a))
        return np.load(f)
    # what the shots themselves hold: the most of any shot, from the kept planes, unrestored
    f = o/'h-most.npy'; g = [i for i, s in enumerate(h['sites']) if s[2] == 1]; W, H = 2*h['rect'][2], 2*h['rect'][3]
    if not f.is_file():
        most = np.zeros((H, W), np.float32)
        for k in range(0, len(h['frames']), 2):
            p = plane(d, h, k); r = np.empty((H, W), np.float32)
            for i in g: dx, dy, _ = h['sites'][i]; r[dy::2, dx::2] = p[i]
            r = np.sqrt(np.maximum(r, 0)/14848+2e-4); most = np.maximum(most, pool(hp(r)))
        np.save(f, up(most))
    most = np.load(f)
    for m, sets in M.items():
        L = rt(get(f'{m}-off', sets|LAYEROFF)); q0 = pool(hp(L)); e = np.zeros(L.shape, bool); e[300:-300, 300:-300] = True
        for arm, more in (('now', {}), ('ring8', RING)):
            a = rt(get(f'{m}-{arm}', sets|more)); q = pool(hp(a)); changed = nd.uniform_filter(np.abs(a-L), 9) > 1e-4
            floor = np.percentile(q0[e], 50); ref = np.minimum(q0, most*1.2)
            bad = e & changed & (q < .4*ref) & (ref > 1.5*floor); lab, n = nd.label(nd.binary_closing(bad, iterations=3)); size = np.bincount(lab.ravel())[1:]; big = np.flatnonzero(size >= 60)+1
            loss = nd.sum((ref-q), lab, big) if len(big) else np.zeros(0); order = big[np.argsort(-loss)][:12]
            print(f'{name}, merge {m}, layer {arm}: {bad.sum()/e.sum():.5f} of the place has lost over 0.6 of real fine structure; {len(big)} spots of 60 px and more; the area the layer touches {changed[e].mean():.3f}', flush=True)
            c = nd.center_of_mass(lab > 0, lab, order) if len(order) else []; print('    ', [(int(X+x), int(Y+y), int(size[l-1])) for (y, x), l in zip(c, order)])
