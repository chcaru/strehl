"""F: thin near things over something farther. A thing: a local top of G(1 px) - G(4 px) in the plane where it is highest, 8 noise spreads or more, gone (under half) 10 planes away on both sides,
its light in that plane no more than 4 times the least light of any plane there (so not a glint), and that plane 8 or more from the one that has most weight at 32 px.
WIN=.. python hairs.py find | tell"""
import sys, json, numpy as np, cv2, replay as r, blocks as b
G = b.Gs; h_of = lambda v: G(v, 1) - G(v, 4)
def find():
    w = r.window(); n = len(w.frames); z = np.load(r.G / 'engine-rule.npz')['winner'][4]; num = {p: q for q, p in enumerate(w.numbers)}; win = np.vectorize(lambda p: num.get(p, -1))(z[::8, ::8]).repeat(8, 0).repeat(8, 1)[:z.shape[0], :z.shape[1]]
    H = np.lib.format.open_memmap(r.G / 'out/height.npy', 'w+', np.float16, (n, z.shape[0] // 2, z.shape[1] // 2)); top = np.full(z.shape, -1e9, np.float32); at = np.zeros(z.shape, np.int16); lit = top.copy(); base = top.copy(); low = np.full(z.shape, 1e9, np.float32)
    for k in range(n):
        v = np.ascontiguousarray(w.planes[k][..., 1]); g4 = G(v, 4); h = G(v, 1) - g4; m = h > top; top[m], at[m], lit[m], base[m] = h[m], k, v[m], g4[m]; low = np.minimum(low, g4); q = h[:h.shape[0] // 2 * 2, :h.shape[1] // 2 * 2]; H[k] = np.maximum(np.maximum(q[::2, ::2], q[1::2, ::2]), np.maximum(q[::2, 1::2], q[1::2, 1::2]))
    peak = (top == cv2.dilate(top, np.ones((9, 9)))) & (top > 8 * np.sqrt((1.8 + .4 * np.maximum(base, 0)) / 12)) & (np.abs(at - win) >= 8) & (win >= 0) & (at > 10) & (at < n - 11) & (base < 4 * np.maximum(low, 3)) & (top > .15 * base); peak[:300], peak[-300:], peak[:, :300], peak[:, -300:] = [False] * 4; P = []
    for i, j in np.argwhere(peak):
        c = np.asarray(H[:, i // 2, j // 2], np.float32); k = at[i, j]
        if max(c[max(k - 10, 0)], c[min(k + 10, n - 1)]) < .5 * c[k]: P.append((int(i), int(j), int(k), int(win[i, j]), float(top[i, j]), float(base[i, j])))
    json.dump(P, open(r.G / 'out/things.json', 'w')); print(r.W, 'thin things 8 or more planes from the one named at 32 px:', len(P), '| nearer (lower plane number):', sum(p[2] < p[3] for p in P))
def heights(v, P): h = cv2.dilate(h_of(np.ascontiguousarray(v[..., 1]).astype(np.float32)), np.ones((3, 3))); return np.array([h[p[0], p[1]] for p in P])
def tell(names=('v-c2', 'v-c3', 'v-placebo')):
    P = json.load(open(r.G / 'out/things.json')); own = np.array([p[4] for p in P]); t = heights(np.load(r.G / 'out/my-rule.npy'), P); has = t > .5 * own; lot = np.random.default_rng(3).permutation(len(P))[:40]; m = np.load(r.G / 'out/v-c2-mask.npy'); act = np.array([m[p[0], p[1]] for p in P]) > .5
    print(r.W, '%d things; today holds over half of the height of %d (%.2f); cure 2 acts at %.2f of them' % (len(P), has.sum(), has.mean(), act.mean())); out = {}
    for n in names:
        c = heights(np.load(r.G / f'out/{n}.npy'), P); q = c / np.maximum(t, 1e-6); o = c / own; out[n] = c
        for word, s in (('all', np.arange(len(P))), ('the 40 by lot', lot)):
            k = s[has[s]]; print('  %-10s %-14s of the %4d that today holds: lose over a tenth of today %.3f, over half %.3f | of own plane, median: today %.2f, cure %.2f | of the %d that today lacks, now held %.2f' % (n, word, len(k), (q[k] < .9).mean(), (q[k] < .5).mean(), np.median(t[k] / own[k]), np.median(o[k]), (~has[s]).sum(), (o[s[~has[s]]] > .5).mean()))
        bad = np.argsort(np.where(has, q, 9))[:8]; print('     worst (x, y, own plane, plane named at 32 px, own height, today, cure):', [(w0 + P[k][1], h0 + P[k][0], P[k][2], P[k][3], round(own[k]), round(float(t[k])), round(float(c[k]))) for k in bad for w0, h0 in [r.window().where(0, 0)]])
    np.savez(r.G / 'out/things-told.npz', own=own, today=t, **{n.replace('-', '_'): v for n, v in out.items()}, lot=lot)
if __name__ == '__main__': (find if sys.argv[1] == 'find' else tell)()
