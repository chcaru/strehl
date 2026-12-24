"""The old 'ground' mask against my outline, and what its rise is made of.    python -B ground4.py      (light; after ground2.py and judge.py)
Old mask: today's render under 25 DN (Gauss 2 px), 80 px in from the window's border. Gain or haze: the captured plane A that is sharp in the cell (judge.py: chosen from the planes alone, r 0.5 and
more) says how much light the skin has. A rise that ends at A's light is detail coming back; a rise past it is foreign light. All on Gauss 1.5 px, so that noise does not count as distance.
Also by the size of what rises: share of the px over 5 DN up whose 12 px surround rises by half as much or more (broad)."""
import cv2
import numpy as np
import own
O = own.OUT + 'gr/'
D = {k: np.load(O + k + '.npy', mmap_mode='r') for k in ('off', 'relative', 'contrast')}
far = np.load(O + 'far-grain.npy', mmap_mode='r')
G = lambda v, s: cv2.GaussianBlur(np.ascontiguousarray(v), (0, 0), s)      # noqa: E731
for tag, name in (('beF', 'beF'), ('beP', 'be/w0')):
    W = own.opened(name)
    j = np.load(own.OUT + 'out/judge-%s.npz' % name.replace('/', '-'))
    h, w = j['A'].shape
    d = {k: np.array(v[W.y:W.y + h, W.x:W.x + w]) for k, v in D.items()}
    f = np.array(far[W.y:W.y + h, W.x:W.x + w])
    inn = cv2.distanceTransform((f == 0).astype(np.uint8), cv2.DIST_L2, 5)
    m = np.zeros((h, w), bool)
    m[80:-80, 80:-80] = G(d['off'], 2)[80:-80, 80:-80] < 25
    print('%s: old mask %d px; inside my outline %.4f, deeper than 20 px %.4f, deeper than 40 px %.4f' % (tag, m.sum(), (f[m] == 0).mean(), (inn[m] > 20).mean(), (inn[m] > 40).mean()))
    for t, z in (('all', m), ('inside', m & (inn > 20)), ('outside', m & (f > 0))):
        print('   %-8s %8d px, median and 99 %%: %s' % (t, z.sum(), ' | '.join('%s %.1f %.1f' % (k, *np.percentile(v[z], (50, 99))) for k, v in d.items())) if z.any() else '   none')
    R, K = j['pair'].shape
    ok = (j['r'] >= .5) & (j['pair'] > 1)
    ok = np.pad(np.kron(ok, np.ones((48, 48), bool)), ((0, h - 48 * R), (0, w - 48 * K)))
    A = G(j['A'].astype(np.float32), 1.5)
    s = {k: G(v, 1.5) for k, v in d.items()}
    z0 = m & (inn > 20) & ok
    print('   judged there: %d px; today over the plane\'s light, median %.2f' % (z0.sum(), np.median((s['off'] / np.maximum(A, 1))[z0])))
    for k in ('relative', 'contrast'):
        e = s[k] - s['off']
        for lo, hi in ((5, 15), (15, 1e9)):
            z = z0 & (e > lo) & (e <= hi)
            q = [np.percentile((v / np.maximum(A, 1))[z], (25, 50, 75)) for v in (s['off'], s[k])]
            n = np.abs(s[k] - A) < np.abs(s['off'] - A)
            print('   %-9s up by %d to %s DN: %.4f of the px | light over the plane\'s, 25 50 75 %%: %.2f %.2f %.2f -> %.2f %.2f %.2f | nearer the plane %.2f, past it by over 20 %% and 3 DN %.2f | broad %.2f' % (
                k, lo, hi if hi < 1e8 else 'all', z.sum() / z0.sum(), *q[0], *q[1], n[z].mean(), (s[k] > np.maximum(1.2 * A, A + 3))[z].mean(), (G(e, 12) > .5 * e)[z].mean()))
