"""The made stack's probes in numpy, with the final formula."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from sim import *
def big_(a, n): return big(a, n)
def run(wrong, dbl=2700., W=96, H=96, P=(36, 42), sg=2., pk=2500., alone=True):
    y, x = np.mgrid[:H, :W].astype(F); d = lambda gx, gy: np.hypot(x-gx, y-gy); G = (12000*np.clip(3-d(36, 32), 0, 1)+12000*np.clip(3-d(72, 68), 0, 1)).astype(F); L = np.where((x >= 46) & (x < 48) & (y < 60) | (x >= 23) & (x < 26) & (y >= 31) & (y < 34), 3000., 0).astype(F)
    z0 = np.zeros((H, W), F); num, den, best, light, near, nl = (z0.astype(float), z0.astype(float), z0.copy(), z0.copy(), z0.copy(), z0.copy())
    for k in range(12):
        l = blur(L, .4+.9*abs(k-10)); 
        if wrong == 'doubled' and k == 2: l = np.where((y < 60) & ((x == 44) | (x == 49)), dbl, 0).astype(F)
        gw = pk*np.exp(-d(*P)**2/(2*sg*sg)).astype(F)*(wrong == 'glow'); s = 100+blur(G, .4+.9*abs(k-2))+l+gw*(k == 6); v = 4+.4*s; e = three(cells((s-blur(s, 1.))**2)); w = grow(np.minimum((np.maximum(e-1.25*KV*three(cells(v)), 0)/1024)**4, 1e30), H, W); num += w*s; den += w
        t = hat(s); q = np.where((t > 0) & (t >= .5*s), np.maximum(t-25*v/np.maximum(t, 1e-6), 0), 0).astype(F); u = q > best; best[u] = q[u]; light[u] = s[u]; b = big(q, 2); u = b > near; near[u] = b[u]; nl[u] = s[u]
    g = (num/np.maximum(den, 1e-30)).astype(F); m = (100+blur(G, .4)+blur(L, .4)).astype(F); cr = (x >= 48) & (x < 50) & (y >= 30) & (y < 34)
    if wrong == 'crumb': m[cr] = 2500
    m = m+pk*np.exp(-d(*P)**2/(2*sg*sg)).astype(F)*(wrong == 'glow')
    M = [m, m, m]
    if wrong == 'red': r = m.copy(); r[(x >= 46) & (x < 48) & (y < 60)] *= 3; M = [r, m, m]
    hm = hat(m); lack = big(np.maximum(hat(g)-np.maximum(hm, 0), 0), 2); N = np.maximum(nl, 1e-6); ov = np.max([(c-nl)/N for c in M], 0); dm = np.max([np.abs(c-nl)/N for c in M], 0); dl = np.abs(g-nl)/N; o = np.maximum(light, 1e-6)
    t = np.minimum(hm, best); q = np.where(t > 0, np.clip(2-np.abs(m-light)/o/.16, 0, 1)*np.clip((np.abs(g-light)-np.abs(m-light))/o/.2, 0, 1)*np.clip(2-ov/.5, 0, 1)*np.clip((1.2-lack/np.maximum(t, 1e-6))/.2, 0, 1), 0).astype(F)
    import cv2; hh = lambda r: m-cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2*r+1, 2*r+1), np.uint8)); r_ = box(hh(2).astype(F), 1)/np.maximum(box(hh(4).astype(F), 1), 1e-6); q = (q*np.clip((r_-.8)/.1, 0, 1)).astype(F) if alone else q
    h = np.maximum(np.maximum(np.clip((dl-dm)/.2, 0, 1), np.clip(2-ov/.12, 0, 1)), q); gd = box((big(q, 2)*h*(near > 0)).astype(F), 1)*np.clip(2-ov, 0, 1)*(near > 0); at = np.s_[26:39, 46]; c = (P[1], P[0]); print('   at the glow: guard %.2f, merge %.0f layer %.0f, narrow/wide %.2f' % (gd[c], m[c], g[c], r_[c])) if wrong == 'glow' else None
    print(wrong, 'guard on the line %.2f..%.2f, on the crumb %.2f, layer on the line %.0f, at the crumb %.0f' % (gd[at].min(), gd[at].max(), gd[cr].max(), g[at].mean(), g[cr].mean()), '| old term at the line %.2f' % float(np.clip((t-big(hat(g), 2))/np.maximum(.2*t, 1e-6), 0, 1)[at].mean()))
for a in (False, True):
    print('stand-alone test', a)
    for w in ('nothing', 'red', 'crumb', 'doubled', 'glow'): run(w, alone=a)
    for P in ((36, 41), (28, 38), (36, 40)):
        for sg in (1.6, 2.): run('glow', P=P, sg=sg, alone=a)
