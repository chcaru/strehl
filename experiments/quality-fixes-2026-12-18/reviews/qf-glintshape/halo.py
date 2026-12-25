"""What stands ROUND a glint: the light 2..8 px and 8..16 px out of the glint's own shape (sharp plane, over half its top) over the sharp plane's own there, and how the fine marks (0.7 less 2.5 px, over the light) agree with the sharp plane's, 2..12 px out.
At the thirteen and at my glints. A place where another plane is the sharp one beside the glint reads as wrong in all pictures alike.   python halo.py <window> <name>=<file> ..."""
import sys, json, numpy as np, cv2; from judge import find, told, T13; from scipy import ndimage as nd; from orient import AT; import bench, pathlib
W = sys.argv[1]; P, own = find(W); X, Y = AT[W]
if W == 'scarab':
    w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; Q = [(o['y'] - Y, o['x'] - X, o['plane']) for o in T13]; own = np.concatenate([[np.asarray(w.planes[q][i - 48:i + 48, j - 48:j + 48]) for i, j, q in Q], own]); P = np.concatenate([Q, P])
b = lambda a, s: cv2.GaussianBlur(np.ascontiguousarray(a).astype('f4'), (0, 0), s); f = lambda a: (b(a, .7) - b(a, 2.5)) / (b(a, 2.5) + 20); G = []
for c in own[..., 1]:
    m = b(c, .8); s = m[43:54, 43:54]; i, j = np.unravel_index(s.argmax(), s.shape); lab, _ = nd.label(m > s.max() / 2); d = nd.distance_transform_edt(lab != lab[43 + i, 43 + j]); G.append(((d >= 2) & (d < 8), (d >= 8) & (d < 16), (d >= 2) & (d < 12)))
def one(c, o, g): r = [np.log((c[k].mean() + 20) / (o[k].mean() + 20)) for k in g[:2]]; x, y = f(c)[g[2]], f(o)[g[2]]; return *r, float(np.corrcoef(x, y)[0, 1]), float((x * y).sum() / (y * y).sum())
n13 = 13 if W == 'scarab' else 0; q = lambda v: '%.2f %.2f %.2f' % tuple(np.quantile(v, (.1, .5, .9)))
for a in sys.argv[2:]:
    n, p = a.split('='); v = np.load(p, mmap_mode='r'); k = 1.
    if 'master' in n: k = np.median(own[:, 40:56, 40:56, 1]) / np.median([v[i - 8:i + 8, j - 8:j + 8, 1] for i, j, _ in P])
    R = np.array([one(np.asarray(v[i - 48:i + 48, j - 48:j + 48, 1]) * k, o[..., 1], g) for (i, j, _), o, g in zip(P, own, G)])
    for t, r in ((('the thirteen', R[:n13]),) if n13 else ()) + (('mine', R[n13:]),): print('%-10s %-14s %-12s light over the sharp plane\'s, 2..8 px out (10 50 90 %%): %s; over 1.5 at %.2f | 8..16 px: %s | fine marks alike %s, strength %s' % (W, n, t, q(np.exp(r[:, 0])), (r[:, 0] > np.log(1.5)).mean(), q(np.exp(r[:, 1])), q(r[:, 2]), q(r[:, 3])), '| alike under .8 at %d, under .5 at %d of %d' % ((r[:, 2] < .8).sum(), (r[:, 2] < .5).sum(), len(r)), flush=True)
    if n13 == 13: print('      the worst of mine:', [(int(X + P[i][1]), int(Y + P[i][0]), int(P[i][2]), round(float(R[i, 2]), 2)) for i in np.argsort(np.where(np.arange(len(R)) >= 13, R[:, 2], 9))[:8]])
