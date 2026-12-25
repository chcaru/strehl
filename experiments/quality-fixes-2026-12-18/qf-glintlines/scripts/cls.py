"""Class of the twelve largest changes: how far the picture is from the nearest single shot (11 x 11 sites, gain free), without and with."""
from sim3 import *
def places(q, p, N=12, gap=16):
    d = box(np.abs(np.sqrt(np.maximum(q, 0))-np.sqrt(np.maximum(p, 0))), 2); d[:20] = d[-20:] = 0; d[:, :20] = d[:, -20:] = 0; r = []
    for _ in range(N): j, i = np.unravel_index(d.argmax(), d.shape); r.append((j, i)); d[max(j-gap, 0):j+gap+1, max(i-gap, 0):i+gap+1] = 0
    return r
def miss(L, q, j, i, r=5):
    s = np.s_[j-r:j+r+1, i-r:i+r+1]; P = np.sqrt(np.maximum(np.array(L[(slice(None), *s)]), 0)); x = np.sqrt(np.maximum(q[s], 0)); a = (P*x).sum((1, 2))/np.maximum((P*P).sum((1, 2)), 1e-6); e = np.sqrt(((x-a[:, None, None]*P)**2).mean((1, 2))); k = int(e.argmin()); return float(e[k]/x.mean()), k
if __name__ == '__main__':
    for key, nf, ab, gr in (('none', '5x5', (0, .2), 2), ('m2_3', '5x5', (0, .2), 2), ('m2_5', '5x5', (0, .2), 2), ('m2_6', '5x5', (0, .2), 2), ('m2_5', 'd21', (0, .2), 2), ('m2_5', '5x5', (.1, .3), 2)):
        for n, (l, z, A4, A8) in S.items():
            for A in (A4, A8):
                g = g_(l, z, key, nf, ab, gr); p, q = A.draw(), A.draw(g); r = [(miss(l.L, p, *x), miss(l.L, q, *x)) for x in places(q, p)]; v = [b[0]/a[0] for a, b in r]
                print(key, nf, ab, gr, n, A.ring, 'nearer %d further %d' % (sum(x < .95 for x in v), sum(x > 1.05 for x in v)), ' '.join('%.2f' % x for x in v), flush=True)
