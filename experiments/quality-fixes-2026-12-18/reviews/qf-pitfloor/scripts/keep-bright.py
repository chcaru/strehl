"""Bright places under the form, on the two kept windows, and where two cuts disagree.    python -B keep-bright.py      (light; after keep-replay.py and hold.py)
Bright = over 3,000 DN (Gauss 1.5 px) in the brightest of the 17 planes round the cell's sharp pair. Light over that brightest, median and 10 %, and share of these px under 0.8 of the sharp plane A."""
import json
import cv2
import numpy as np
import own
K = own.OUT + 'keep/'
G = lambda v, s: cv2.GaussianBlur(v.astype(np.float32), (0, 0), s)      # noqa: E731
for t in ('beetle', 'scarab'):
    x, y, w, h = json.load(open('G:/strehl-work/tb3-window/store2/%s/window.json' % t))['rect']
    z, q = np.load(K + t + '-replay.npz'), np.load(own.OUT + 'out/hold-%s.npz' % t)
    arms = {n: own.pic(np.fromfile(K + '%s-%s.f32' % (t, p), '<f4').reshape(12, h, w)) for n, p in (('ENGINE today', 'off/light-card'), ('ENGINE haze rule', 'haze/light-card'), ('ENGINE per-level', 'level/light-processor'))}
    arms |= {n: z[n][1] for n in ('rule cf', 'cf from 1', 'cf 1, sure', 'form .03', 'form .1', 'form .03, no part 2')}
    ok = np.pad(np.kron(q['ok'], np.ones((48, 48), bool)), [(0, a - 48 * b) for a, b in zip(q['A'].shape, q['ok'].shape)])
    A, top = G(q['A'], 1.5), q['top']
    m = ok & (A > 3000)
    print('%s: %d bright px of the sharp plane (over 3,000 DN)' % (t, m.sum()))
    for n, v in arms.items():
        r = G(v, 1.5)[m] / A[m]
        print('   %-20s light over the sharp plane\'s: 10, 50, 90 %%: %.2f %.2f %.2f; under 0.8 at %.3f, over 1.25 at %.3f' % (n, *np.percentile(r, (10, 50, 90)), (r < .8).mean(), (r > 1.25).mean()))
    f, k = z['form .03'][1], z['rule cf'][1]
    e = np.abs(f - k) * ok
    for i in range(4):
        r, c = np.unravel_index(np.argmax(e), e.shape)
        print('   greatest change of the form: upright (%d, %d): haze rule %.0f, form %.0f, plane A %.0f, brightest near plane %.0f' % (2 * y + r, 9503 - 2 * x - c, k[r, c], f[r, c], q['A'][r, c], top[r, c]))
        e[max(r - 40, 0):r + 40, max(c - 40, 0):c + 40] = 0
    if t == 'beetle':
        p = np.load('G:/strehl-work/qf-pitfloor/stage/choice-beP-three.npz')
        W = own.opened('be/w0')
        x0, y0, x1, y1 = max(2 * x, W.x) + 200, max(2 * y, W.y) + 200, min(2 * (x + w), W.x + W.w) - 200, min(2 * (y + h), W.y + W.h) - 200
        a, b = f[y0 - 2 * y:y1 - 2 * y, x0 - 2 * x:x1 - 2 * x], p['all, foreign .03'][y0 - W.y:y1 - W.y, x0 - W.x:x1 - W.x]
        d = np.abs(a - b)
        bad = d > .2 * np.maximum(b, 25)
        n, lab, st, ce = cv2.connectedComponentsWithStats(cv2.dilate(bad.astype(np.uint8), np.ones((15, 15))))
        print('   the form from two cuts: over 20 %% apart at %d px in %d groups; largest at upright %s' % (bad.sum(), n - 1, [(int(y0 + ce[i][1]), int(9503 - x0 - ce[i][0]), int(st[i][4])) for i in np.argsort(-st[1:, 4])[:4] + 1]))
