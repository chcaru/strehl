"""The fringe under the glint, along its length (rows 5505 to 5508, x 3912 to 3932), green and red: the finished newer final, before, now; and in the root of the light the newer merge, the other merge and three sharp planes. The teeth are the
tops along the row over the straight line between the dips at their sides. Then a trial in memory: the newer final's light over 3926,5507 as well (r 3, 4 and as one longer shape with the old disc): the heights, all fallen tops within 16 px, the lights added at the rim."""
from base3 import *
import tifffile
M = [np.rot90(tifffile.memmap(p, mode='r'), 1) for p in ('G:/strehl-work/qf-scarabglints/mixed-final/master.tiff', F / 'green-scarab-CANDIDATE-no-grid/merge/master.tiff')]; V = [arr(q) for q in (NEWER, BEFORE, BOTH)]
r0, r1, a, b = 5505, 5508, 3912, 3932; pick = lambda v: np.float32(v[r0 - Y:r1 - Y + 1, a:b + 1]).mean(0) / 257; print('x', a, 'to', b)
for c in (1, 0): [print('rg'[1 - c] if 0 else 'rgb'[c], n, np.round(pick(v)[:, c]).astype(int).tolist()) for n, v in zip(('newer ', 'before', 'now   '), V)]
q = np.load(O / 'cubes-one.npz'); key = '3926,5507'; z = np.float32(q[key]); x0, y0 = 3926 - 24, 5507 - 24; s = z[142:145].mean(0)[r0 - y0:r1 - y0 + 1, a - x0:b - x0 + 1].mean(0); m = [np.sqrt(np.maximum(np.array(v[r0:r1 + 1, a:b + 1], np.float32), 0)).mean(0) for v in M]; k = s[-6:].mean() / m[0][-6:].mean()
for c in (1, 0): [print('rgb'[c], n, np.round(v[:, c], 1).tolist()) for n, v in (('light newer', m[0] * k), ('light other', m[1] * k), ('shot       ', s))]
h = 22; x, y = 3924, 5506; N, C = (crop(v, x, y, h) for v in (V[0], V[2])); i, j = np.mgrid[-h:h + 1, -h:h + 1]; soft = lambda d, r: (lambda t: t * t * (3 - 2 * t))(np.clip((r + 4 - d) / 4, 0, 1))[..., None]; t = [N, C]; f0 = ff(N); f1 = ff(C)
def fell(e): t_ = (f0 == mx(f0)) & (f0 >= 6) & (mx(ff(e)) < .8 * f0); t_[:7] = t_[-7:] = 0; t_[:, :7] = t_[:, -7:] = 0; return [(int(x + v - h), int(y + u - h), 'rgb'[c], round(float(f0[u, v, c])), round(float(mx(ff(e))[u, v, c]))) for u, v, c in np.argwhere(t_)]
print('now   fallen near it', fell(C))
for r in (3, 4, 5, 6):
    e = C + soft(np.hypot(i - 1, j - 2), r) * (N - C); print('r', r, 'fallen near it', fell(e), '| highest light added', round(float((ff(e) - f0)[8:-8, 8:-8].max()), 1), 'before', round(float((f1 - f0)[8:-8, 8:-8].max()), 1), '| px over 1 step', int((np.abs(e - C).max(-1) > 1).sum())); t.append(e)
p = z[142:145].mean(0); p = np.roll(p, (1, 2), (0, 1))[2:47, 2:47]; t.append(np.clip(p * (N.reshape(-1, 3).mean(0) / p.reshape(-1, 3).mean(0)), 0, 255)); w = np.s_[6:38, 6:38]; sheet('v6', [tile([v[w] for v in (t[0], t[1], t[3], t[5], t[6])], '3924,5506 newer | NOW | with r4 at 3926,5507 | with r6 | shot', 9)])
