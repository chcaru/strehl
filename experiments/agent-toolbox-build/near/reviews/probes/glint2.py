"""Point 1. From out/glint.npz: where the step is, against fair references; the sheets at 1:1 and 3:1."""
from base import *
z = dict(np.load(OUT / 'glint.npz')); x0, y0 = z['corner']; X, Y, R = 4137, 4517, 40
today, sharp, shot, call, laid = (z[k] for k in ('today', 'sharp', 'shot', 'call', 'laid'))
i, j = np.indices(laid.shape); d = np.hypot(i + y0 - Y, j + x0 - X)
plain = np.clip((R - d) / 2 + .5, 0, 1).astype(np.float32)
soft = lambda m, s: cv2.GaussianBlur(m, (0, 0), s)
mix = lambda m: today + m[..., None] * (sharp - today)
arms = {'the call': laid, 'a plain circle': plain, 'the edge, 6 px soft': np.minimum(soft(laid, 3), plain), 'the edge, 12 px soft': np.minimum(soft(laid, 5), 1) * (d < R + 1)}
g = lambda v: v[..., 1]
print('call = my mix of the same mask:', np.abs(mix(laid) - call).max())
def own(m):
    """How much light the edge adds: the difference of the two merges where the mask passes a half, over their light, px by px along it."""
    e = (m > .5) ^ cv2.erode((m > .5).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    lit = (g(today) + g(sharp)) / 2; rel = np.abs(g(sharp) - g(today)) / np.maximum(cv2.GaussianBlur(lit, (0, 0), 3), 5)
    return e, rel
for name, m in arms.items():
    e, rel = own(m)
    out = [float(np.median(seam(mix(m), m, r, glint=60000).step)) for r in (sharp, today, shot)]
    s = seam(mix(m), m, sharp, glint=60000)
    print(f'{name:22}: median step against sharp {out[0]:+.3f}, today {out[1]:+.3f}, shot {out[2]:+.3f}; 1 in 10 over {np.quantile(np.abs(s.step), .9):.3f}; jump along the edge: median {np.median(rel[e]):.3f}, over a tenth at {np.mean(rel[e] > .1):.0%} of {e.sum()} px')
# a line that can be passed: the same mask slid to places round about whose two merges are the same thing in kind: how large is the jump of a circle by lot
lot = np.random.default_rng(7); some = []
for _ in range(200):
    a, b = lot.integers(-90, 91, 2); q = np.hypot(i + y0 - Y - a, j + x0 - X - b); m = np.clip((R - q) / 2 + .5, 0, 1); e, rel = own(m); some.append(np.median(rel[e]))
print('a plain circle of 40 px laid by lot, 200 of them: jump along it, tenth, middle, nine tenths', np.round(np.quantile(some, [.1, .5, .9]), 3))
s = seam(call, laid, sharp, glint=60000); print('pieces:', np.round(s.step, 3)); print('beside:', np.round(s.beside, 3), 'zeros', int((s.beside == 0).sum()), 'of', len(s.beside))
# where: angle of the worst jump
e, rel = own(laid); p, q = np.nonzero(e & (rel > .3)); ang = np.degrees(np.arctan2(p + y0 - Y, q + x0 - X)) % 360
print('px of the edge with a jump over 30 %, by twelfths of the circle (0 = right, 90 = down):', np.histogram(ang, 12, (0, 360))[0])
C = np.s_[int(Y - y0 - 64):int(Y - y0 + 64), int(X - x0 - 64):int(X - x0 + 64)]
white = np.quantile(shot[C][..., 1], .97)
v = {'merge today': today, 'the one call': call, 'sharp shot, plane 140': shot}
cells = [show(a[C], white) for a in v.values()]
edge = cells[1].copy(); e, _ = own(laid); edge[e[C]] = (255, 0, 255)
print(row(cells, 3, OUT / 'glint-3to1.png', titles=list(v)), row(cells + [edge], 1, OUT / 'glint-1to1.png'))
print(row([show(mix(m)[C], white) for m in arms.values()][:3], 3, OUT / 'glint-edges.png', titles=list(arms)[:3]))
print(row([edge, show(sharp[C], white), cells[0]], 3, OUT / 'glint-where.png', titles=['where the edge runs', 'sharp planes everywhere', 'today']))
