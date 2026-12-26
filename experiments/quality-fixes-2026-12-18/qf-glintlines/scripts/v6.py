"""The witness must be in focus: its own sharpness (energy of the fine band over the light) beside the greatest of any shot, in a square of 2r+1. Faults and kept places by the guard's mean over the changed sites, and H, H2, G by v3."""
import v3
from v3 import *
PT = {'dragonfly': [('k', 1626, 1919), ('k', 2778, 3551), ('k', 2748, 3293), ('k', 2772, 3639), ('k', 1678, 2595), ('k', 1642, 1888), ('F', 2398, 4743), ('F', 2712, 2972)], 'scarab': [('F', 3587, 5579), ('?', 3905, 5821), ('?', 4407, 4013)], 'beetle': [('F', 5021, 3558), ('F', 4504, 4830), ('F', 4347, 4102), ('k', 4431, 4603), ('?', 4300, 3266), ('?', 4253, 3622)]}
def maps(n, r):
    f = ME/f'stack/{n}-foc{r}.npz'
    if f.exists(): z = np.load(f); return z['w'], z['m'], z['b'], z['l']
    l = S[n][0]; sh = l.m.shape; b, li, w, m = (np.zeros(sh, F) for _ in range(4))
    for k in range(l.K):
        room(); y = np.array(l.L[k]); v = np.array(l.V[k]); t = hat(y); s = np.where((t > 0) & (t >= .5*y), np.maximum(t-25*v/np.maximum(t, 1e-6), 0), 0); h = y-blur(y, 1.); e = np.maximum(box(h*h, r)-KV*box(v, r), 0)/np.maximum(box(y, r), 1.)**2
        m = np.maximum(m, e); u = s > b; b[u] = s[u]; li[u] = y[u]; w[u] = e[u]
    np.savez(f, w=w, m=m, b=b, l=li); return w, m, b, li
def g6(l, r, lo, hi):
    w, m, b, li = maps(l.name, r); hm = hat(l.m); hg = big(hat(l.g), 2); t = np.minimum(hm, b); f = np.sqrt(w/np.maximum(m, 1e-12)); s = np.where((t > 0) & (li > 0), np.clip((t-hg)/np.maximum(.2*t, 1e-6), 0, 1)*np.clip(2-np.abs(l.m-li)/np.maximum(li, 1e-6)/.12, 0, 1), 0)
    if hi: s = s*np.clip((f-lo)/(hi-lo), 0, 1)
    return box(big(s, 2), 1)
def pts(f):
    for n, L in PT.items():
        l, A4, A8 = v3.S[n]; g = f(l); d = np.abs(l.g-l.m); o = []
        for t, x, y in L:
            i, j = map(int, l.w.site(x, y)); s = np.s_[max(j-8, 0):j+9, max(i-8, 0):i+9]; u = d[s]*A8.mask[s]*l.v1[s]; o.append(f'{t}{x},{y} {(u*np.minimum(g[s], 1)).sum()/max(u.sum(), 1e-6):.2f}')
        print('    ', n, ' '.join(o), flush=True)
if __name__ == '__main__':
    for r in (2, 4, 6):
        for lo, hi in ((0, 0), (.8, .95), (.9, 1.)):
            if not hi and r > 2: continue
            f = lambda l: g6(l, r, lo, hi); judge(f'witness in focus r {r} ramp {lo}..{hi}', f, True); pts(f)
