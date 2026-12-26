"""The made stack of the test, in numpy, to choose a glint as strong over its line as the real one is (6 % of the ridge)."""
from sim import *
def made(peak, step, line=3000., W=96, H=96):
    y, x = np.mgrid[:H, :W].astype(F); d = lambda gx, gy: np.hypot(x-gx, y-gy); gl = lambda gx, gy: peak*np.clip(3-d(gx, gy), 0, 1); G = (gl(36, 32)+gl(72, 68)).astype(F); L = np.where((x >= 46) & (x < 48) & (y < 60), line, 0).astype(F); ring = (d(72, 68) >= 5.5) & (d(72, 68) < 6.5); kk = taps(1.); kv = KV*1.25
    num = np.zeros((H, W)); den = num.copy(); best = np.zeros((H, W), F); light = best.copy()
    for k in range(12):
        s = 100+blur(G, .4+step*abs(k-2))+blur(L, .4+step*abs(k-10)); v = 4+.4*s; e = three(cells((s-blur(s, 1.))**2))*1.; vc = three(cells(v)); z = np.maximum(e-kv*vc, 0)/1024; w = grow(np.minimum(z**4, 1e30), H, W); num += w*s; den += w
        t = hat(s); q = np.where((t > 0) & (t >= .5*s), t-25*v/np.maximum(t, 1e-6), 0); u = q > best; best[u] = q[u]; light[u] = s[u]
    g = (num/np.maximum(den, 1e-30)).astype(F); m = (100+blur(G, .4)+blur(L, .4)+1500*ring).astype(F); at = np.s_[26:39, 46]; hm = hat(m); t = np.minimum(hm, best); more = np.clip((t-big(hat(g), 2))/np.maximum(.2*t, 1e-6), 0, 1); a = np.clip(2-np.abs(m-light)/np.maximum(light, 1e-6)/.12, 0, 1); s = np.where((t > 0) & (light > 0), more*a, 0); gd = box(big(s, 2), 1)
    print('glint', peak, 'step', step, '| line: merge %.0f shot %.0f layer %.0f..%.0f guard %.2f | at the ring: guard %.2f' % (m[at].mean(), light[at].mean(), g[at].min(), g[at].max(), gd[at].min(), gd[ring].max()))
for p in (60000, 20000, 12000, 8000):
    for st in (.9, 1.4): made(float(p), st)
