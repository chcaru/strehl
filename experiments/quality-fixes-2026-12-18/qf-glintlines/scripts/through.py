"""through.py <subject> X,Y half zoom out planes...: merge, layer, core, mask, own plane map, and planes, in luma"""
from gl import *
n, P, H, Zm, out = sys.argv[1], tuple(map(int, sys.argv[2].split(','))), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; l = Layer(n); i, j = map(int, l.w.site(*P)); s = np.s_[j-H:j+H, i-H:i+H]
A = np.array(l.L[(slice(None), *s)]); V = np.array(l.V[(slice(None), *s)]); E = np.array([box((a-blur(a, 1.))**2, 2)/np.maximum(KV*box(v, 2), 1e-6) for a, v in zip(A, V)]); k0 = E.argmax(0); snr = E.max(0)
wt = np.array([grow(np.minimum(z**4, 1e30), *l.m.shape)[s] for z in l.Z]); kg = (wt*np.arange(l.K)[:, None, None]).sum(0)/np.maximum(wt.sum(0), 1e-30)
ref = np.percentile(l.m[s], 60); t = lambda q: np.uint8(255*np.clip(q/(q+3*ref)*1.2, 0, 1)**(1/1.8)); u = lambda q: np.uint8(255*np.clip(q, 0, 1))
tiles = [('merge', t(l.m[s])), ('layer', t(l.g[s])), ('core', u(l.core[s])), ('mask', u(l.mask[s])), ('own plane', u(k0/l.K)), ('layer plane', u(kg/l.K)), ('snr', u(np.log10(np.maximum(snr, 1))/5))]+[('plane %s' % k, t(A[int(k)])) for k in sys.argv[6:]]
R = []
for a, q in tiles:
    q = np.rot90(q, 1).repeat(Zm, 0).repeat(Zm, 1); q = np.pad(q, ((14, 2), (0, 3))); cv2.putText(q, a, (2, 11), 0, .4, 255, 1); R.append(q)
C = 7
while len(R) % C: R.append(np.zeros_like(R[0]))
cv2.imwrite(out, np.vstack([np.hstack(R[a:a+C]) for a in range(0, len(R), C)])); print('own planes', np.bincount(k0.ravel()).argsort()[::-1][:12], 'layer planes %.0f..%.0f' % (kg.min(), kg.max()), 'at centre', k0[H, H], round(float(kg[H, H]), 1))
