"""Round 2's replay: the layer in three colours, the witness of the site (own) and of the neighbourhood (near: the shot that shows the strongest thin lit thing within two sites, and its colours here)."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from sim import *
def st(n):
    f = ME/f'stack/{n}-wit.npz'
    if f.exists(): return np.load(f)
    L, V, R, B = (np.load(ME/f'stack/{n}-{c}.npy', mmap_mode='r') for c in 'lvrb'); sh = L.shape[1:]; o = {}
    for t in ('own', 'near'): o[t] = np.zeros(sh, F); o[t+'c'] = np.zeros((3, *sh), F); o[t+'k'] = np.zeros(sh, np.int16)-1; o[t+'v'] = np.zeros(sh, F)
    for k in range(len(L)):
        room(); y = np.nan_to_num(np.array(L[k])); v = np.array(V[k]); t = hat(y); s = np.where((t > 0) & (t >= .5*y), np.maximum(t-25*v/np.maximum(t, 1e-6), 0), 0).astype(F)
        for a, q in (('own', s), ('near', big(s, 2))):
            u = q > o[a]; o[a][u] = q[u]; o[a+'k'][u] = k; o[a+'v'][u] = v[u]
            for c, p in enumerate((R[k], y, B[k])): o[a+'c'][c][u] = np.array(p)[u]
    np.savez(f, **o); return o
class R2:
    def __init__(s, n):
        s.n = n; s.l = Layer(n); s.m = np.load(ME/f'stack/{n}-m3.npy'); s.g = np.load(ME/f'stack/{n}-g3.npy'); s.w = dict(st(n)); s.hm, s.hg = hat(s.m[1]), big(hat(s.g[1]), 2); s.arms = {'today': ('lowpass', 4), 'ring-8': ('layer', 8)}
    def pic(s, arm, guard):
        l = s.l; A = Arm(l, *s.arms[arm]); g = guard if guard is not None else 0
        if guard is not None: A.core = (A.core*(1-g)).astype(F); A.mask = np.where(l.den > 0, box(big(A.core, A.R), A.R//2), 0); A.k = big(A.core, 1)
        M = A.mask*(1-g); o = []
        for m, y in zip(s.m, s.g):
            if A.ring == 'layer': t = y
            else: e = blur(m-y, .5); t = np.where(A.k >= 1, y, A.k*y+(1-A.k)*(m-np.maximum(e, 0)))
            o.append(m+M*(t-m))
        return np.array(o), M
def v1(s):
    w = s.w; t = np.minimum(s.hm, w['own']); li = w['ownc'][1]; q = np.where((t > 0) & (li > 0), np.clip((t-s.hg)/np.maximum(.2*t, 1e-6), 0, 1)*np.clip(2-np.abs(s.m[1]-li)/np.maximum(li, 1e-6)/.12, 0, 1), 0); return box(big(q, 2), 1)
def show(out, rows, H=12, Z=6):
    """rows: (tag, [(name, 3xhxw or hxw)], (i, j))"""
    im = []
    for tag, T, (i, j) in rows:
        c = np.s_[max(j-H, 0):j+H, max(i-H, 0):i+H]; ref = None; R = []
        for nm, q in T:
            if q.ndim == 3:
                v = np.stack([p[c] for p in q], -1); ref = ref or float(np.percentile(v[..., 1], 60))+1; v = np.uint8(255*np.clip(v/(v+2.5*ref)*1.15, 0, 1)**(1/1.8))
            else: v = np.uint8(255*np.clip(q[c], 0, 1))[..., None].repeat(3, 2)
            v = np.rot90(v, 1).repeat(Z, 0).repeat(Z, 1); v = np.pad(v, ((14, 2), (0, 3), (0, 0))).copy(); v = cv2.resize(v, (2*H*Z+3, 2*H*Z+16)) if v.shape[:2] != (2*H*Z+16, 2*H*Z+3) else v; cv2.putText(v, nm, (2, 11), 0, .36, (255,)*3, 1); R.append(v)
        im.append(np.hstack(R))
    cv2.imwrite(out, np.vstack(im)[..., ::-1])
if __name__ == '__main__':
    P = {'dragonfly': [(2398, 4743), (2778, 3551), (1820, 5552), (3155, 4707), (3274, 3108)], 'beetle': [(4925, 3714), (3957, 3594), (5294, 3247), (4504, 4830)], 'scarab': [(4343, 5208), (4869, 4976)]}; rows = []
    for n, L in P.items():
        s = R2(n); g = v1(s); a, M0 = s.pic('today', None); b, M1 = s.pic('today', g)
        for p in L:
            i, j = map(int, s.l.w.site(*p)); w = s.w; k = int(np.bincount(w['neark'][j-2:j+3, i-2:i+3].ravel()+1).argmax())-1; kl = int(np.argmax(s.l.Z[:, min(j//8, s.l.Z.shape[1]-1), min(i//8, s.l.Z.shape[2]-1)]))
            sh = lambda k: np.array([np.load(ME/f'stack/{n}-{c}.npy', mmap_mode='r')[k] for c in 'rlb'])
            rows.append((p, [(f'{p[0]},{p[1]} merge', s.m), (f'shot {k}', sh(k)), (f'shot {kl}', sh(kl)), ('layer', s.g), ('today', a), ('guard 1', b), ('mask', M0), ('guard', g), ('witness own', w['ownc']), ('witness near', w['nearc']), ('has', (w['near'] > 0).astype(F))], (i, j)))
    show('work/r2a.png', rows)
