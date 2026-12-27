"""The refused master, lines 1 and 2: the step at the mask's edge, and the two finished pictures under the mask."""
from fin8 import *
CAM = lambda v: v @ M.CAMERA * 14848
def told(d, m, lab): return f'{lab:<34} 99 % {np.quantile(d[m], .99):6.2f}  99.9 % {np.quantile(d[m], .999):6.2f}  most {d[m].max():5.1f}; joined over 12: ' + str(sorted((int(s) for s in cv2.connectedComponentsWithStats(((d > 12) & m).astype(np.uint8), None, None, None, 8)[2][1:, 4]), reverse=True)[:4])
for name in NAMES:
    w, (x0, y0), F, cure = his(name); h, wd = w.shape; N = np.load(R / f'out/N-{name}.npy'); mF, mN = (np.load(R / f'out/mask{k}-{name}.npy') for k in 'FN'); q = rimmed(name); i, j = np.nonzero(q); s = np.s_[i.min():i.max() + 1, j.min():j.max() + 1]; print('##', name)
    for lab, v, m in (('F', F, mF), ('N', N, mN), ('N 4 % brighter', N * 1.04, mN), ('N 8 % brighter', N * 1.08, mN), ('N 12.5 % brighter', N * 1.125, mN)):
        t = []
        for z in (s, np.s_[:, :]):
            st = np.asarray(bench.seam(CAM(M.mix(v, cure, m))[z], m[z], CAM(F if lab == 'F' else N)[z], glint=1e9).step); t.append(f'signed {np.median(st):+.4f} +- {1.25 * st.std() / len(st) ** .5:.4f}, without sign {np.median(np.abs(st)):.4f} ({len(st)})')
        print(f'  step, mix {lab:<18} {t[0]} | with the rim {t[1]}', flush=True)
    e = 48; x, y, W, H = x0 + e, y0 + e, wd - 2 * e, h - 2 * e; c = np.s_[e:e + H, e:e + W]; a = {k: part(k, x, y, W, H).astype(np.float32) / 257 for k in 'FN'}; m = ((mF > 0) | (mN > 0))[c]; r = q[c]; d = np.abs(a['N'] - a['F']).max(2)
    print('  finished N against F, codes: ' + told(d, m & r, 'under the mask')); print('   ' + told(d, m, 'the same with the rim')); far = ~m & r; print(f'    outside the mask: 99.9 % {np.quantile(d[far], .999):.2f}, most {d[far].max():.1f}')
    A = {k: owner(v, x0, y0, x, y, W, H).astype(np.float32) / 257 for k, v in (('F', M.mix(F, cure, mF)), ('cure', cure), ('N8', M.mix(N * 1.08, cure, mN)))}
    for k in ('cure', 'N8'): print('    MUST FAIL ' + told(np.abs(A[k] - A['F']).max(2), m & r, k))
    l = (a['N'] - a['F']).mean(2)[m & r]; print(f'    light of N less F under the mask: mean {l.mean():+.3f}, spread {l.std():.3f}'); z = np.where(m & r, d, 0); at = []
    for _ in range(6): u, v = np.unravel_index(z.argmax(), z.shape); at.append((int(v + x), int(u + y), round(float(z[u, v]), 1))); z[max(u - 25, 0):u + 25, max(v - 25, 0):v + 25] = 0
    print('    largest', at)
