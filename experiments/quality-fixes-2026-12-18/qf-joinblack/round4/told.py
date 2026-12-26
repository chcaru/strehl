"""The named places from the trace, a line a size: today's winner and the rule's; what the rule's winner adds there over its own noise and over its true noise, its pooled evidence by the rule; the same pooled evidence of the plane that wins the finest size today; and how many planes' weights stand at the ceiling, today and with the rule.
    python -B told.py <subject> [glints]"""
from sim import *
z = np.load(OUT / ('trace-%s.npz' % sys.argv[1]))
Q, V = z['planes'], z['v']
top = lambda ev, k: (P[k] * np.log(np.maximum((ev - GATE) / GATE / REF, 1e-30)) >= 80).sum()
if __name__ == '__main__':
    for n, (kind, at) in enumerate(zip(z['kind'], z['at'])):
        if kind == 'glint':
            break
        a, b = z['won'][:, n]
        fine = list(Q).index(a[0]) if a[0] >= 0 else 0
        print('%s %s' % (kind, at))
        for k in range(BANDS):
            i = list(Q).index(b[k]) if b[k] >= 0 else 0
            d, s, t = V[i, n, k], V[fine, n, k], V[list(Q).index(a[k]) if a[k] >= 0 else 0, n, k]
            print('  size %d  today %4d rule %4d | light %7.0f extra %5.1f  adds own %8.3g true %8.3g  pooled %8.3g band %7.0f | fine plane: light %7.0f extra %5.1f adds %8.3g pooled %8.3g band %7.0f | today\'s: pooled today %8.3g rule %8.3g band %7.0f | ceiling %d -> %d' % (
                k, a[k], b[k], d[0], d[2] / d[1], d[3], d[4], d[5], d[7], s[0], s[2] / s[1], s[3], s[5], s[7], t[6], t[5], t[7], top(V[:, n, k, 6], k), top(V[:, n, k, 5], k)))
