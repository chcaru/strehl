"""Is the rise past plane A foreign light, or a bit of skin at another depth?    python -B ground5.py      (light, under 3 GB; after ground4.py)
A generous reference: the BRIGHTEST of the planes within 8 of A at that px (Gauss 1.5 px). Light over that by 20 % and 3 DN is in none of them. Then the crops: the 200 px square with the most of it."""
import cv2
import numpy as np
import own
O = own.OUT + 'gr/'
C = ('off', 'relative', 'contrast')
D = {k: np.load(O + k + '.npy', mmap_mode='r') for k in C}
far = np.load(O + 'far-grain.npy', mmap_mode='r')
G = lambda v, s: cv2.GaussianBlur(np.ascontiguousarray(v), (0, 0), s)      # noqa: E731
rows = []
for tag, name in (('beF', 'beF'), ('beP', 'be/w0')):
    W = own.opened(name)
    j = np.load(own.OUT + 'out/judge-%s.npz' % name.replace('/', '-'))
    h, w = j['A'].shape
    pad = ((0, h - 48 * j['pair'].shape[0]), (0, w - 48 * j['pair'].shape[1]))
    P = np.pad(np.kron(j['pair'], np.ones((48, 48), int)), pad)
    ok = np.pad(np.kron((j['r'] >= .5) & (j['pair'] > 1), np.ones((48, 48), bool)), pad)
    top = np.zeros((h, w), np.float32)
    for i in range(W.n):
        z = np.abs(P - i) <= 8
        if (z & ok).any():
            v = G(own.pic(W.plane(i)).astype(np.float32), 1.5)
            top[z] = np.maximum(top[z], v[z])
    d = {k: np.array(v[W.y:W.y + h, W.x:W.x + w]) for k, v in D.items()}
    f = np.array(far[W.y:W.y + h, W.x:W.x + w])
    inn = cv2.distanceTransform((f == 0).astype(np.uint8), cv2.DIST_L2, 5) > 20
    old = np.zeros((h, w), bool)
    old[80:-80, 80:-80] = G(d['off'], 2)[80:-80, 80:-80] < 25
    s = {k: G(v, 1.5) for k, v in d.items()}
    over = {k: (v > np.maximum(1.2 * top, top + 3)) & ok & inn for k, v in s.items()}
    for t, z in (('old mask, inside', old & inn & ok), ('all skin of the window', inn & ok)):
        print('%s %s, %d px: brighter than all 17 near planes: %s' % (tag, t, z.sum(), ' | '.join('%s %.4f' % (k, v[z].mean()) for k, v in over.items())))
        for k in C[1:]:
            u = z & (s[k] - s['off'] > 15)
            print('      %s: of the px up by over 15 DN (%.4f), %.2f are; of those today, the same px %.2f' % (k, u.sum() / z.sum(), over[k][u].mean(), over['off'][u].mean()))
    b = cv2.boxFilter((over['relative'] & old & (s['relative'] - s['off'] > 5)).astype(np.float32), -1, (200, 200))
    b[:100], b[-100:], b[:, :100], b[:, -100:] = [0] * 4
    r, c = np.unravel_index(np.argmax(b), b.shape)
    cut = np.s_[r - 100:r + 100, c - 100:c + 100]
    A = j['A'][cut]
    print('   crop %s: upright origin (%d, %d), 200 px, plane %d, white at 80 DN; mean light %s, plane %.1f' % (tag, W.y + r - 100, 9503 - (W.x + c) - 100, P[r, c], ' '.join('%.1f' % v[cut].mean() for v in d.values()), A.mean()))
    rows.append(np.hstack([np.pad((np.clip(own.upright(v) / 80, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), 2, constant_values=255) for v in (*(v[cut] for v in d.values()), A)]))
cv2.imwrite('../crops/ground-skin.png', np.vstack(rows))
