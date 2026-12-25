"""Every block of 24 px against its sharp plane: where round 4 lost what today or the reviewed form held. Good: strength .75 to 1.5 and likeness over .8.   python blocks5.py <window>"""
import sys, os; W = os.environ['WIN'] = sys.argv[1]
import numpy as np, cv2, sheet as sh, replay as r
C = 24; Gs = lambda v, s: cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REPLICATE); fine = lambda v: Gs(v, .8) - Gs(v, 3)
def cut(v): h, w = v.shape[0] // C, v.shape[1] // C; return v[:h * C, :w * C].reshape(h, C, w, C).mean((1, 3), dtype=np.float64)
z = np.load(r.G / 'out/blocks.npz'); q = z['ref']; rim = 684 if W == 'dragonfly' else 300; H, Wd = z['s1'].shape; ok = np.zeros((H, Wd), bool); e = -(-rim // C); ok[e:-e, e:-e] = True; ok &= (z['light'] > 20) & (z['common'] > .7) & (z['s2'] > 1) & (z['bn'] > 2 * .3 * np.sqrt(1.8 + .4 * z['light'])); J = {}
for n in sh.PIC: f = fine(np.ascontiguousarray(np.load(sh.REF + W + sh.PIC[n] + '.npy', mmap_mode='r')[..., 1])); a, b, c = cut(f * f) - cut(f) ** 2, cut(q * q) - cut(q) ** 2, cut(f * q) - cut(f) * cut(q); J[n] = np.sqrt(a / np.maximum(b, 1e-9)), c / np.sqrt(np.maximum(a * b, 1e-12))
good = {n: (s > .75) & (s < 1.5) & (l > .8) for n, (s, l) in J.items()}; print(W, 'blocks', ok.sum(), {n: '%.3f good' % g[ok].mean() for n, g in good.items()}); g, t, o = good['round 4'], good['today'], good['reviewed']
print('  today good, round 4 not: %d; the other way %d | reviewed good, round 4 not: %d; the other way %d' % ((t & ~g & ok).sum(), (g & ~t & ok).sum(), (o & ~g & ok).sum(), (g & ~o & ok).sum())); print('  strength, middle of all blocks good in all three:', {n: round(float(np.median(J[n][0][ok & g & t & o])), 3) for n in J}); d = np.where(ok & t & ~g, J['today'][1] - J['round 4'][1] + abs(J['round 4'][0] - 1) - abs(J['today'][0] - 1), -9)
P = [(sh.AT[W][0] + j * C + 12, sh.AT[W][1] + i * C + 12, int(z['s2'][i, j])) for i, j in zip(*np.unravel_index(np.argsort(-d.ravel())[:5], d.shape))]
for x, y, k in P: i, j = (y - sh.AT[W][1]) // C, (x - sh.AT[W][0]) // C; print('   %d,%d plane %d' % (x, y, k), {n: '%.2f/%.2f' % (J[n][0][i, j], J[n][1][i, j]) for n in J})
sh.sheet(W, P[:4], ['today', 'reviewed', 'round 4'], f'../tmp/lost-{W}.png')
import weave as V; c0 = V.weave(V.A); H_ = V.halo
for n in ('reviewed', 'round 4'): c = V.weave(np.load(sh.REF + W + sh.PIC[n] + '.npy', mmap_mode='r')[..., 1]); a = np.bincount(V.own[(c > .04) & (c0 < .02) & H_], minlength=V.N + 1)[V.ids] >= 30; print('  new weave,', n, a.sum(), 'of', len(a))
