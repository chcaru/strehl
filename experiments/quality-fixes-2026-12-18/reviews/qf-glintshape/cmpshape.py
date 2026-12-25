"""My form against the lane's kept picture; and line I, and the torn rims, by my own counts. python cmpshape.py <window>"""
import sys, numpy as np; from orient import upright, grid; from scipy import ndimage as nd; from rims_ import band, torn
W = sys.argv[1]; O = 'G:/strehl-work/qf-review-pitfit/out/'; L = f'G:/strehl-work/qf-glintshape/{W}/'; R = 'G:/strehl-work/qf-pitdiscs/ref/' + W
mine = upright(0, np.load(O + W + '-shape/light.npy')); s = upright(0, np.load(O + W + '-shape/sum.npy'))[..., 1]; np.save(O + W + '-mine.npy', mine); v = np.load(L + 'v-form.npy'); t = np.load(R + '-today.npy'); r4 = np.load(R + '-q3-r4.npy'); m = grid(np.load(O + W + '-shape/mask.npy')); lm = grid(np.load(L + 'm-form.npy'))
d = np.abs(mine - v)[..., 1]; k = lm > .5; print(W, 'mask: mine over a half %.3f, the lane\'s %.3f, both %.3f' % ((m > .5).mean(), k.mean(), ((m > .5) & k).mean())); c = np.abs(v - t)[..., 1]
print('green, mine to the lane\'s where it acts: DN at 50 90 99 %%: %s; within 5 %% of the light + 5 DN: %.3f | the lane\'s to today: %s; %.3f' % (np.quantile(d[k], (.5, .9, .99)).round(1), (d < .05 * v[..., 1] + 5)[k].mean(), np.quantile(c[k], (.5, .9, .99)).round(1), (c < .05 * v[..., 1] + 5)[k].mean()))
lo = upright(0, np.load(O + W + '-state/low.npy'))[..., 1]; s0 = upright(0, np.load(O + W + '-state/sum0.npy'))[..., 1]; e = np.zeros(lo.shape, bool); e[300:-300, 300:-300] = True; bound = lo - 6 * np.sqrt(1.8 + .4 * np.maximum(lo, 0)); ls = np.load(L + 'sum-form.npy')
for n, a, q in (('mine', s, m > .5), ('the lane\'s sum, my count', ls, k), ('today, where the lane acts', s0, k)): print('line I %-28s %.3f of the px where it acts' % (n, ((a < bound) & (lo > 40))[q & e].mean()))
b = band(t); P = {'today': t, 'round 4': r4, 'form (lane)': v, 'form (mine)': mine}
for n, p in P.items(): x = torn(p); print('torn px at today\'s rims, %-12s %.2f %%' % (n, 100 * x[b].mean()), '| at its own glints\' rims %.2f %%' % (100 * x[band(p)].mean()))
