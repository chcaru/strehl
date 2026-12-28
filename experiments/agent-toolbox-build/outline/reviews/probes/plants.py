import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import cv2, numpy as np, tifffile, json, collections, gc
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-outline/scripts'); from bench import crumbs
from bench.photograph import opened
G = 'G:/strehl-work/'; n, seed = sys.argv[1], int(sys.argv[2]); r = np.random.default_rng(seed)
F, B = {'butterfly': (G + 'tb4-trial-butterfly/v-velvet.tiff', G + 'tb-outline/measured/butterfly.npy'), 'scarab': (G + 'finals-2026-12-26/green-scarab-a2.tif', G + 'tb-outline/measured/scarab-finished.npy')}[n]
a = np.array(opened(F)); body = np.load(B); H, W = body.shape; off = cv2.distanceTransform(1 - body, cv2.DIST_L2, 5); lit = a.max(2)
thin = body & (1 - cv2.dilate(cv2.erode(body[::2, ::2], np.ones((13, 13), np.uint8)), np.ones((15, 15), np.uint8)).repeat(2, 0).repeat(2, 1)[:H, :W]); used = np.zeros((H, W), np.uint8); lot = []
def shape(kind, x, y):
    m = np.zeros((241, 241), np.uint8)
    if kind == 'speck': cv2.circle(m, (120, 120), int(r.integers(2, 7)), 1, -1)
    elif kind == 'clump': [cv2.circle(m, (120 + int(r.integers(-7, 8)), 120 + int(r.integers(-7, 8))), int(r.integers(4, 8)), 1, -1) for _ in range(6)]
    else:
        t, L = r.uniform(0, 3.14), r.uniform(25, 55); cv2.line(m, (int(120 - L*np.cos(t)), int(120 - L*np.sin(t))), (int(120 + L*np.cos(t)), int(120 + L*np.sin(t))), 1, 3)
    return m
def put(what, kind, d, m, x, y, code):
    c = np.s_[y-120:y+121, x-120:x+121]; s = np.minimum(cv2.GaussianBlur(m.astype(np.float32), (0, 0), .7), 1)[..., None]; a[c] = np.maximum(a[c], (s * code * 257 * r.uniform(.75, 1, 3)).astype(np.uint16)); used[c] |= m; ys, xs = np.nonzero(m); lot.append(dict(what=what, kind=kind, d=d, code=code, px=[(int(q) + y - 120, int(p) + x - 120) for q, p in zip(ys, xs)]))
def try_(what, kind, d, where, ok, tries=9000):
    ys, xs = where
    for _ in range(tries):
        i = int(r.integers(len(ys))); y, x = int(ys[i]), int(xs[i])
        if not (125 < x < W - 125 and 125 < y < H - 125): continue
        c = np.s_[y-120:y+121, x-120:x+121]; m = shape(kind, x, y)
        if used[c][cv2.dilate(m, np.ones((61, 61), np.uint8)) > 0].any() or not ok(m > 0, c): continue
        return put(what, kind, d, m, x, y, int(r.integers(16, 201)))
    print('no room for', what, kind, d)
for d in (8, 16, 32, 64):
    where = np.nonzero((off > d) & (off < d + 60) & (lit < 4 * 257))
    for kind in ['speck'] * 6 + ['clump'] * 4 + ['fibre'] * 4: try_('crumb', kind, d, where, lambda m, c: d - 1.5 <= off[c][m].min() <= d + 2.5 and lit[c][m].max() < 4 * 257)
pocket = np.nonzero((cv2.morphologyEx(thin, cv2.MORPH_CLOSE, np.ones((61, 61), np.uint8)) > 0) & (lit < 3 * 257))
for kind in ['speck'] * 8 + ['clump'] * 4: try_('crumb between hairs', kind, 0, pocket, lambda m, c: lit[c][m].max() < 4 * 257)
core = np.nonzero(cv2.erode(body[::4, ::4], np.ones((11, 11), np.uint8)).repeat(4, 0).repeat(4, 1)[:H, :W])
for kind in ['speck'] * 4 + ['clump'] * 4: try_('crumb on the animal', kind, 0, core, lambda m, c: True)
hair = np.nonzero(thin & (lit > 40 * 257)); [try_('glint on a hair', 'speck', 0, hair, lambda m, c: True) for _ in range(10)]
edge = np.nonzero((off > 0) & (off < 2)); done = 0
while done < 10:                                       # hairs drawn out from the animal
    i = int(r.integers(len(edge[0]))); y, x = int(edge[0][i]), int(edge[1][i])
    if not (125 < x < W - 125 and 125 < y < H - 125): continue
    c = np.s_[y-120:y+121, x-120:x+121]; k = np.unravel_index(off[c].argmax(), (241, 241)); t = np.arctan2(k[0] - 120, k[1] - 120); L = r.uniform(50, 110); m = np.zeros((241, 241), np.uint8); cv2.line(m, (int(120 - 8*np.cos(t)), int(120 - 8*np.sin(t))), (int(120 + L*np.cos(t)), int(120 + L*np.sin(t))), 1, 2)
    if used[c][cv2.dilate(m, np.ones((61, 61), np.uint8)) > 0].any() or off[c][m > 0].max() < L * .8: continue
    put('hair from the animal', 'hair', 0, m, x, y, int(r.integers(16, 140))); done += 1
del used, thin, off, lit, body, core, edge, hair, pocket, where; tifffile.imwrite("../out/planted.tif", a); del a; gc.collect(); f = crumbs("../out/planted.tif"); o = f.animal; mask, bd = f.mask, o.body; T = collections.defaultdict(collections.Counter)
for p in lot:
    ys, xs = np.array(p['px']).T; fnd, inn = mask[ys, xs].mean(), bd[ys, xs].mean(); un = any(u.box[0] - 3 <= xs.mean() <= u.box[0] + u.box[2] + 3 and u.box[1] - 3 <= ys.mean() <= u.box[1] + u.box[3] + 3 and u.name in ('loose hair', 'faint hair') for u in o.unsure)
    w = 'found' if fnd > .3 else 'in the animal' + (', named' if un else '') if inn > .3 else 'left out of both'; key = p['what'] + (f" at {p['d']} px" if p['d'] else ''); T[key][w] += 1
    if p['d']: T[f"  {p['kind']} at {p['d']}"][w] += 1
for k in T: print(n, seed, k, dict(T[k]))
print('all found', len(f))
