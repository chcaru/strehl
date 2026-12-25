"""Glints by MY rule on a window, and the lane's thirteen; area and top in each picture.  python judge.py <window> <name>=<file.npy (h, w, 3) upright> ...
My rule (planes only): the window is cut in cells of 64 px; in each the brightest px of green over all planes (3 x 3 mean), if it is over 8 times the middle of the lit light and 40 px from the edge band. No test of its size, of its
neighbours or of clipping. Left out: any within 24 px of the thirteen. Its own plane: where it is brightest.
Area: px joined to the top (within 48 px) over HALF of the picture's own top there. Also 'fixed': over half of the SHARP plane's top. The lane's: px of 32 x 32 over a third of their own 99 %."""
import sys, json, pathlib, numpy as np, cv2, bench; from scipy import ndimage as nd; from orient import AT
EDGE = dict(beetle=300, scarab=200, dragonfly=684); REF = 'G:/strehl-work/qf-pitdiscs/ref/'; O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); T13 = json.load(open('G:/strehl-work/qf-glintshape/ref/thirteen.json'))
b3 = lambda g: cv2.blur(np.ascontiguousarray(g).astype(np.float32), (3, 3))
def find(W):
    f = O / f'{W}-myglints.npz'
    if f.exists(): z = np.load(f); return z['P'], z['own']
    w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; X, Y = AT[W]; h = w.shape; top = np.zeros(h, np.float32); at = np.zeros(h, int)
    for q in range(len(w.frames)): m = b3(w.planes[q][..., 1]); k = m > top; top[k] = m[k]; at[k] = q
    t = np.load(REF + W + '-today.npy')[..., 1]; lit = np.median(t[t > 40]); e = max(EDGE[W], 64); P = []
    for i in range(e, h[0] - e - 63, 64):
        for j in range(e, h[1] - e - 63, 64):
            a, b = np.unravel_index(top[i:i + 64, j:j + 64].argmax(), (64, 64)); a, b = a + i, b + j
            if top[a, b] > 8 * lit and top[a, b] >= top[a - 8:a + 9, b - 8:b + 9].max() and not (W == 'scarab' and any(np.hypot(o['x'] - X - b, o['y'] - Y - a) < 24 for o in T13)): P.append((a, b, at[a, b]))
    P = np.array(P); own = np.zeros((len(P), 96, 96, 3), np.float32)
    for q in np.unique(P[:, 2]):
        p = np.asarray(w.planes[int(q)])
        for k in np.flatnonzero(P[:, 2] == q): own[k] = p[P[k, 0] - 48:P[k, 0] + 48, P[k, 1] - 48:P[k, 1] + 48]
    np.savez(f, P=P, own=own); print(W, 'lit middle %.0f; my glints %d' % (lit, len(P))); return P, own
def told(c, level=None):
    m = b3(c); s = m[43:54, 43:54]; a, b = np.unravel_index(s.argmax(), s.shape); t = s.max(); lab, _ = nd.label(m >= (t if level is None else level) / 2); return t, (lab == lab[43 + a, 43 + b]).sum() if m[43 + a, 43 + b] >= (t if level is None else level) / 2 else 0
if __name__ == '__main__':
    W = sys.argv[1]; P, own = find(W); X, Y = AT[W]; base = np.array([told(c[..., 1]) for c in own]); lane = lambda c: (c[32:64, 32:64, 1] > np.percentile(c[32:64, 32:64, 1], 99) / 3).sum(); l0 = np.array([lane(c) for c in own]); tt = None
    q = lambda v: '%.2f %.2f %.2f %.2f' % tuple(np.quantile(v, (.05, .5, .9, .99))); out = {}
    print(W, len(P), 'glints of mine; of them over 12..300 px by the lane\'s measure (it would take them)', ((l0 >= 12) & (l0 <= 300)).sum())
    for a in sys.argv[2:]:
        n, f = a.split('='); v = np.load(f, mmap_mode='r'); C = np.stack([v[i - 48:i + 48, j - 48:j + 48, 1] for i, j, _ in P]); r = np.array([told(c) for c in C]); fx = np.array([told(c, t)[1] for c, t in zip(C, base[:, 0])]); l = np.array([(c[32:64, 32:64] > np.percentile(c[32:64, 32:64], 99) / 3).sum() for c in C]); tt = r[:, 0] if tt is None else tt; out[n] = np.c_[r[:, 1] / base[:, 1], r[:, 0] / base[:, 0], l / l0, r[:, 0] / tt]
        print('  %-16s area at half its own top, over the sharp plane\'s 5 50 90 99 %%: %s, over 1.5 at %.2f, under .5 at %.2f | at half the sharp top %s | lane\'s area %s, over 1.5 %.2f | top over the sharp top %s | over the first\'s: least %.2f, under .9: %d' % (n, q(r[:, 1] / base[:, 1]), (r[:, 1] > 1.5 * base[:, 1]).mean(), (r[:, 1] < .5 * base[:, 1]).mean(), q(fx / base[:, 1]), q(l / l0), (l > 1.5 * l0).mean(), q(r[:, 0] / base[:, 0]), (r[:, 0] / tt).min(), (r[:, 0] < .9 * tt).sum()), flush=True)
        if W == 'scarab': c = [(np.asarray(v[o['y'] - Y - 16:o['y'] - Y + 16, o['x'] - X - 16:o['x'] - X + 16, 1])) for o in T13]; print('        the thirteen, the lane\'s count:', np.round([(x > np.percentile(x, 99) / 3).sum() / o['sharp'] for x, o in zip(c, T13)], 2))
        if out[n][:, 0].max() > 1.5 or (out[n][:, 3] < .9).any():
            k = np.argsort(-out[n][:, 0])[:5]; print('        largest:', [(int(X + P[i, 1]), int(Y + P[i, 0]), int(P[i, 2]), round(float(out[n][i, 0]), 1)) for i in k], 'dimmest over the first:', [(int(X + P[i, 1]), int(Y + P[i, 0]), int(P[i, 2]), round(float(out[n][i, 3]), 2)) for i in np.argsort(out[n][:, 3])[:5]])
    np.savez(O / f'{W}-judged.npz', **out)
