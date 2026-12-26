"""What every plane shows at every size at the named places and at the glints, as the fold reads it: today and with the rule.
    python -B trace.py <subject>            writes trace-<subject>.npz: per place, plane, size: light, own noise, extra noise, detail's energy over own noise (extra taken off), the same over the true noise, and the pooled evidence of both"""
from spots import *
from sim import *

name = sys.argv[1]
h = head(name)
at = [(*where(h, *p), kind, p) for kind, d in (('veil', VEILS), ('purple', PURPLE), ('line', LINES), ('keep', KEEP)) for p in d.get(name, [])]
if name != 'beetle':
    z = np.load('G:/strehl-work/qf-joinblack/fin/%s/found.npz' % name)
    at += [(int(i) // 2, int(j) // 2, 'glint', (int(i), int(j), int(q))) for i, j, q in z['P']]
row = {}


def look(q, a, evs, F, L):
    d = row.setdefault(q, np.zeros((len(at), BANDS, 9), 'f4'))
    for k in range(BANDS):
        f = F[k]
        for n, (i, j, *_) in enumerate(at):
            u = min(i >> k, f.e.shape[0] - 1), min(j >> k, f.e.shape[1] - 1)
            if a == 'rule':
                d[n, k, 1:5] = f.own[u], f.more[u], max(f.e[u] - TIMES * f.beta * f.more[u], 0) / (f.beta * f.own[u]), f.e[u] / (f.beta * (f.own[u] + f.more[u]))
                d[n, k, 5] = evs[k][u] / LEVELS[k]
                d[n, k, 7] = L[k][u]
                d[n, k, 0] = (2 * f.own[u] - READ2) / GAIN
            else:
                d[n, k, 6] = evs[k][u] / LEVELS[k]


r = fold(name, {'today': today, 'rule': rule}, picture=False, look=look)
won = np.array([[[r[a][1][k][min(i >> k, r[a][1][k].shape[0] - 1), min(j >> k, r[a][1][k].shape[1] - 1)] for k in range(BANDS)] for i, j, *_ in at] for a in ('today', 'rule')])
np.savez(OUT / ('trace-%s.npz' % name), planes=np.array(list(row)), v=np.stack(list(row.values())), won=won, kind=np.array([a[2] for a in at]), at=np.array([str(a[3]) for a in at]))
