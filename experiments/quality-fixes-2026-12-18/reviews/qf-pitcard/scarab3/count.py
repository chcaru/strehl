"""Rules 1a, 1b, 4.   python -B count.py"""
from lib3 import *
from scipy import ndimage as nd
import gc
def patches(p):
    lab, k = nd.label(p > .25); return lab, nd.find_objects(lab), np.bincount(lab.ravel(), minlength=k + 1)
raw = lambda a: np.concatenate([np.asarray(master(a)[y:y + 512, :, 1], 'f4') for y in range(0, 9504, 512)])
def weak(p, q):
    lab, box, size = patches(p); r = []
    for i, b in enumerate(box, 1):
        if 9 <= size[i] <= 2000: m = lab[b] == i; r.append((q[b][m].sum() / p[b][m].sum(), (b[1].start + b[1].stop) // 2, (b[0].start + b[0].stop) // 2, size[i], p[b][m].max() * 14848, q[b][m].max() * 14848))
    return np.array(r)
def torn(p, plant=False):
    lab, box, size = patches(p); p = p.copy() if plant else p; r = []
    if plant:
        for i, b in enumerate(box, 1):
            if 9 <= size[i] <= 2000 and i % 10 == 0: yx = np.argwhere(lab[b] == i); c = yx[len(yx) // 2] + [b[0].start, b[1].start]; p[c[0], c[1]:c[1] + 3] = 0
    hole = p < .35 * cv2.medianBlur(p, 5)
    for i, b in enumerate(box, 1):
        if 9 <= size[i] <= 2000: s = tuple(slice(max(t.start - 3, 0), t.stop + 3) for t in b); n = (hole[s] & nd.binary_dilation(lab[s] == i, iterations=2)).sum(); r.append((n, (b[1].start + b[1].stop) // 2, (b[0].start + b[0].stop) // 2, size[i]))
    return np.array(r)
g = {a: raw(a) for a in ARMS}
for p, q in (('C', 'K2'), ('C', 'K3'), ('K2', 'K3'), ('K2', 'C'), ('K3', 'C'), ('K3', 'K2')):
    r = weak(g[p], g[q]); w = r[r[:, 0] < .5]; w = w[np.argsort(-w[:, 4])]; print('glints of %s, light in %s: %d, middle %.3f, 1 %% point %.2f, under half %d, over twice %d' % (p, q, len(r), np.median(r[:, 0]), np.percentile(r[:, 0], 1), len(w), (r[:, 0] > 2).sum()), flush=True)
    np.save(O / ('weak-%s-%s.npy' % (p, q)), w); [print('     %d,%d %d px light %.2f peak %.0f to %.0f' % (*v[1:4], v[0], *v[4:])) for v in w[:26]] if q == 'K3' else None
T = {a: torn(g[a]) for a in ARMS}; T['must fail'] = torn(g['C'], True)
for a, t in T.items(): print('torn, %s: %d of %d patches with 3 holes or more; 10 or more: %d; holes in all %d' % (a, (t[:, 0] >= 3).sum(), len(t), (t[:, 0] >= 10).sum(), t[:, 0].sum())); np.save(O / ('torn-%s.npy' % a.replace(' ', '-')), t)
at = lambda t: t[t[:, 0] >= 3][:, 1:3]; near = lambda a, b: np.array([len(b) and np.hypot(*(b - q).T).min() <= 15 for q in a], bool)
for a, b in (('K2', 'C'), ('K3', 'C'), ('C', 'K3'), ('K3', 'K2'), ('K2', 'K3')): n = at(T[a])[~near(at(T[a]), at(T[b]))]; print('torn in %s and not in %s: %d' % (a, b, len(n)), n[:24].tolist())
