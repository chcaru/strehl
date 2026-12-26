import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r8 import *
s = R2('beetle'); w = s.l.w; i, j = map(int, w.site(4925, 3714)); c = np.s_[j-8:j+9, i-8:i+9]; K = len(w.fr); Z = s.l.Z
wk = grow(np.minimum(Z[80]**4, 1e30), w.h, w.w)[c]; num = np.zeros((12, 17, 17)); den = np.zeros((17, 17)); S = {}
for k in range(K):
    g = grow(np.minimum(Z[k]**4, 1e30), w.h, w.w)[c]
    if g.max() <= 0: continue
    a = np.array(w.read(k, tuple(range(12))))[(slice(None), *c)]; num += np.where(g > 0, g*a, 0); den += g; S[k] = a
g = num/np.maximum(den, 1e-30); m = np.fromfile(w.dir/'whole.f32', '<f4').reshape(12, w.h, w.w)[(slice(None), *c)]; sites = w.about['sites']; on = np.zeros((17, 17), bool); on[3:14, 3:14] = True; on &= m[1:3].mean(0) > .4*m[1:3].mean(0)[3:14, 3:14].max(); print('sites on the line', on.sum(), 'shots that weigh', len(S))
def full(a): 
    f = np.zeros((3, 34, 34)); [f[cc, y::2].__setitem__((slice(None), slice(x, None, 2)), a[q]) for q, (x, y, cc) in enumerate(sites)]; return f
fm, fg = full(m), full(g); d = lambda a, b, u: float(np.abs(a-b)[u].mean()/b[u].mean())
for q, nm in enumerate(('red', 'green', 'blue')):
    ix = [p for p, t in enumerate(sites) if t[2] == q]; print(nm, 'site means: layer off merge', round(d(g[ix].mean(0), m[ix].mean(0), on), 3), '| pixel by pixel', round(float(np.mean([np.abs(g[p]-m[p])[on].mean() for p in ix])/m[ix].mean(0)[on].mean()), 3))
# place of the line across, per row of px, each colour: the centre of light (the line runs along the lying x, or y)
for nm, f in (('merge', fm), ('layer', fg)) + tuple((f'shot {k}', full(S[k])) for k in sorted(S, key=lambda k: -float(grow(np.minimum(Z[k]**4, 1e30), w.h, w.w)[j, i]))[:4]):
    v = np.maximum(f[:, :, 8:26]-np.percentile(f[:, :, 8:26], 40, axis=1, keepdims=True), 0); y = np.arange(34)[None, :, None]; cen = (v*y).sum(1)/v.sum(1); print(f'{nm:8s} green - red {np.median(cen[1]-cen[0]):+.2f} px, blue - red {np.median(cen[2]-cen[0]):+.2f} px, width of green {np.median(np.sqrt((v[1]*(y[0]-cen[1])**2).sum(0)/v[1].sum(0))):.2f}')
np.save('work/dline.npy', np.array([fm, fg]))
im = [np.uint8(255*np.clip(np.stack([f[q]/fm[q].max() for q in range(3)], -1)*1.1, 0, 1)**.6).repeat(9, 0).repeat(9, 1) for f in (fm, fg)]; im += [np.uint8(255*np.clip(f[1]/fm[1].max(), 0, 1)**.6)[..., None].repeat(3, 2).repeat(9, 0).repeat(9, 1) for f in (fm, fg)]; cv2.imwrite('work/dline2.png', np.rot90(np.hstack(im))[..., ::-1])
