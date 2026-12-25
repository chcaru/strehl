"""The worst places of cure 2: blocks outside the two pits where it goes farther from the sharp plane, by light and by grain; and the largest change."""
import sys, numpy as np, replay as r, blocks as b, crops, cv2
base, c = (np.load(r.G / f'out/{n}.npy')[..., 1].astype(np.float32) for n in ('my-rule', 'v-c2')); q = np.load(r.G / 'out/blocks.npz'); ok = b.usable(q); w = crops.win(); x0, y0 = w.where(0, 0)
g = lambda v: b.Gs(v, 2); R = g(q['refl']); wrong = lambda v: b.cut(np.abs(g(v) - R)) / np.maximum(b.cut(R), 10); d = wrong(c) - wrong(base); ch = b.cut(np.abs(g(c) - g(base))); s0, a0 = b.judge(base); s1, a1 = b.judge(c); agree = np.abs(q['s1'] - q['s2']) <= 5
print('blocks judged %d (two picks agree in %d) | light nearer to the sharp plane by over 10 %%: %d, farther: %d | where the picks disagree: nearer %d, farther %d; pass before %d, after %d of %d' % (ok.sum(), (ok & agree).sum(), (d[ok & agree] < -.1).sum(), (d[ok & agree] > .1).sum(), (d[ok & ~agree] < -.1).sum(), (d[ok & ~agree] > .1).sum(), ((s0 >= .5) & (a0 >= .5))[ok & ~agree].sum(), ((s1 >= .5) & (a1 >= .5))[ok & ~agree].sum(), (ok & ~agree).sum()))
def top(word, key, m, n=5):
    out = []; key = np.where(m, key, -1e9).copy()
    while len(out) < n:
        i, j = np.unravel_index(key.argmax(), key.shape)
        if key[i, j] < -1e8: break
        x, y = x0 + int(j) * 24 + 12, y0 + int(i) * 24 + 12; key[max(i - 3, 0):i + 4, max(j - 3, 0):j + 4] = -1e9
        if r.W == 'beetle' and min(np.hypot(x - 4950, y - 3580), np.hypot(x - 4587, y - 3810)) < 80: continue
        out.append((x, y, [int(q['s1'][i, j]), int(q['s2'][i, j])])); print(word, (x, y), '32 px names %d, contrast %d | light: sharp %.0f today %.0f cure %.0f | strength, alike: today %.2f %.2f, cure %.2f %.2f' % (q['s1'][i, j], q['s2'][i, j], b.cut(R)[i, j], b.cut(base)[i, j], b.cut(c)[i, j], s0[i, j], a0[i, j], s1[i, j], a1[i, j]))
    return out
P = top('farther in light:', d, ok, 4); Q = top('largest change:', ch / np.sqrt(np.maximum(b.cut(R), 20)), ok, 4); S = top('grain lost:', np.minimum(a0, 1) * np.minimum(s0, 1) - np.minimum(a1, 1) * np.minimum(s1, 1), ok & (s0 > .5) & (a0 > .5), 4)
crops.sheet(P, r.G / 'worst-light.png', arms=('my-rule', 'v-c2', 'v-by5')); crops.sheet(Q, r.G / 'worst-change.png', arms=('my-rule', 'v-c2', 'v-by5')); crops.sheet(S, r.G / 'worst-grain.png', arms=('my-rule', 'v-c2', 'v-by5'))
