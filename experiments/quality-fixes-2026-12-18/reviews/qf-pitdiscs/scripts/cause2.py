"""B1 further: why some flat blocks had lost the grain before the clamp and others not; blocks against the rule; the rim's detail as predictor."""
import numpy as np, replay as r, blocks as b
from cause import auc
z = np.load(r.G / 'out/blocks.npz'); cz = np.load(r.G / 'out/cause.npz'); ok = cz['ok'] & cz['agree']; flat = cz['flat'] & cz['agree']; w = r.window()
F = np.load(r.G / 'out/fine.npy', mmap_mode='r'); n = len(w.frames); V = np.stack([b.cut(np.asarray(F[k]) ** 2) for k in range(n)]); L = np.stack([b.cut(np.ascontiguousarray(w.planes[k][..., 1])) for k in range(n)]); s = z['s2']; ii, jj = np.indices(s.shape)
snr = V / (1.8 + .4 * L); far = np.stack([np.abs(k - s) > 8 for k in range(n)]); D = np.where(far, snr, 0).max(0) / snr[s, ii, jj]; con = V / np.maximum(L, 1) ** 2; Dc = np.where(far, con, 0).max(0) / con[s, ii, jj]
print('detail over noise of the best far plane against the sharp plane: ROC area %.2f; flat share where the far plane has more: %.3f (%d blocks), where it has less: %.4f (%d)' % (auc(D[ok], flat[ok]), flat[ok & (D > 1)].mean(), (ok & (D > 1)).sum(), flat[ok & (D <= 1)].mean(), (ok & (D <= 1)).sum()))
print('  of the flat blocks the far plane has more in %.2f; and by detail over light, more in %.2f' % ((D[flat] > 1).mean(), (Dc[flat] > 1).mean()))
raw = r.upright(w, np.load(r.G / 'out/raw-rule.npy')); st, al = b.judge(raw); held = (st >= .5) & (al >= .5); off = np.abs(z['winners'] - s) > 8; far2 = off[0] | off[1]; far8 = off[2] | off[3]; low = b.cut(np.ascontiguousarray(raw[..., 1])) - z['light']
print('flat blocks %d: the sum before the clamp still held the grain in %.2f' % (flat.sum(), held[flat].mean()))
for name, m in (('2 or 4 px from a far plane', flat & far2), ('2 and 4 px both right', flat & ~far2), ('  of these 8 or 16 px from a far plane', flat & ~far2 & far8), ('  of these all four within 8 planes', flat & ~far2 & ~far8)): print('   %-42s %3d blocks, grain held before the clamp in %.2f, the sum is %5.0f DN from the sharp plane at the median' % (name, m.sum(), held[m].mean() if m.any() else np.nan, np.median(low[m]) if m.any() else np.nan))
for name, m in (('2 px', off[0]), ('4 px', off[1]), ('8 px', off[2]), ('16 px', off[3])): print('   grain held before the clamp where the %s winner is far: %.2f of %d; where it is near: %.2f of %d' % (name, held[flat & m].mean(), (flat & m).sum(), held[flat & ~m].mean(), (flat & ~m).sum()))
X, Y = 3072, 2560
def tell(name, m, key, k=6):
    q = np.argwhere(m); q = q[np.argsort(key[m])][:k]; print(name, [(X + int(j) * 24 + 12, Y + int(i) * 24 + 12, 'G %.1f D %.1f plane %d strength %.2f alike %.2f' % (z['G'][i, j], D[i, j], s[i, j], *(x[i, j] for x in b.judge(np.load(r.G / 'out/my-rule.npy'))))) for i, j in q])
dark = ok & (z['light'] < np.quantile(z['light'][ok], .3))
tell('flat with the least far light:', flat, z['G']); tell('flat though no far plane has more detail over noise:', flat & (D <= 1), D)
good = dark & ~flat; tell('dark, the most far light, not flat:', good, -z['G']); print('dark blocks with G over 10 that are not flat: %d of %d' % ((good & (z['G'] > 10)).sum(), (dark & (z['G'] > 10)).sum()))
np.savez(r.G / 'out/cause2.npz', D=D, held=held)
