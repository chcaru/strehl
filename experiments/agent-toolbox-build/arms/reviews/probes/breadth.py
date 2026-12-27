"""The look at the cures, item 6: is a net that is long and thin named, and is a hard edge kept out? The SHIPPED `_nets`, on a real place, with
strips of mesh and holes laid into the merge that has the fewest squares. Columns: squares counted more; cells with 12 or more; cells NAMED as left; as 'more net'."""
from rev import *
import bench, cv2
from bench import arms, price
n = sys.argv[1]; w = opened(n).wide; more = dict(filled_by=w.build, camera=None if w.about.get('noise') else 'ILCE-7CR:100')
a = arms(w, {'today': {}, 'whole': {'STREHL_SITE_LIFT_DETAIL': 'whole'}}, **more)
P = sys.modules['bench.price']; N = sys.modules['bench.nets']
p = price(w, a['today'], a['whole']); d = p._w._measured['drawn', 40]; held = p._w._measured['near', 40].held
def ask(before, v):
    p.worst = {}; p._nets(before, v, d, held); q = p.net
    return q['after'] - q['before'], int((q['cells'] >= P.NETTED).sum()), len(q['left']), len(p.worst.get('more net', [])), q
print('=====', n, 'the arms themselves')
for name in a:
    *_, q = ask(a['whole'].light, a[name].light); c = q['cells']; big = np.argwhere(c >= P.NETTED)
    named = {tuple(v[:2]) for v in q['left']}
    print(name, 'squares', q['after'], '| cells of 12 or more', len(big), '| named', q['left'])
    v = (held.net(a[name].light) > N.OVER).astype('u1')
    for i, j in big:
        cell = v[i * 20:i * 20 + 20, j * 20:j * 20 + 20]; open_ = cv2.morphologyEx(v, cv2.MORPH_OPEN, np.ones((2, 2), 'u1'))[i * 20:i * 20 + 20, j * 20:j * 20 + 20]
        if open_.sum() < P.NETTED: print('   not named:', p.where(i, j), 'squares', int(cell.sum()), 'broad', int(open_.sum()))
base = a['whole'].light; i, j = np.indices(base.shape[:2]); y0, x0 = p._corner[1], p._corner[0]
mid = cv2.GaussianBlur(np.asarray(base, np.float32), (0, 0), 4); sign = (-1.) ** (i + j)
# The lit, judged cell with most judged cells round it, far from a cut.
j_ = cv2.boxFilter(p.judged.astype('f4'), -1, (9, 9)); ci, cj = np.unravel_index((j_ * p.judged).argmax(), j_.shape); ci, cj = ci * 40 + 20, cj * 40 + 20
g = sorted(p.glints, key=lambda g: -g['before'])[len(p.glints) // 3]; gi, gj = g['y'] - y0, g['x'] - x0
print('strips through', x0 + cj, y0 + ci, '| rings round the glint', x0 + gj, y0 + gi)
r = np.hypot(i - gi, j - gj); near = (np.abs(i - ci) < 150) & (np.abs(j - cj) < 150)
shapes = {'upright strip': lambda W: near & (j - cj >= 0) & (j - cj < W), 'strip at 45 degrees': lambda W: near & (np.abs((i - ci) - (j - cj)) < W * .707),
          'ring round a glint, from 8 px': lambda W: (r >= 8) & (r < 8 + W)}
for what, f in shapes.items():
    for W in (4, 6, 8, 10, 12, 16, 24):
        out = []
        for C in (.04, .08, .16, .3):
            m = f(W); v = base + (m * sign * C)[..., None].astype('f4') * mid
            out.append('%5d %3d %2d %2d' % ask(base, v)[:4])
        print(f'{what:30} {W:3} px wide, mesh of 4, 8, 16, 30 %:', ' | '.join(out))
print('hard edges: a place multiplied by k with no fade')
for k in (.3, .7, 2.):
    for what, m in {**{f'square, corner moved {s} px': (np.abs(i - ci - s) < 30) & (np.abs(j - cj - s) < 30) for s in (0, 1)},
                    'square turned 45 degrees': np.abs(i - ci) + np.abs(j - cj) < 42, 'square turned 20 degrees': np.maximum(np.abs((i - ci) * .94 + (j - cj) * .342), np.abs((j - cj) * .94 - (i - ci) * .342)) < 30,
                    'round, 30 px': np.hypot(i - ci, j - cj) < 30, 'round, 6 px': np.hypot(i - ci, j - cj) < 6, 'slot 2 px wide': near & (np.abs(j - cj + .5) < 1), 'slot 1 px wide': near & (j == cj),
                    'slot 3 px wide': near & (np.abs(j - cj) < 2), 'long edge': near & (j > cj), 'long edge at 45 degrees': near & (i - ci > j - cj)}.items():
        v = base.copy(); v[m] *= k; r_ = ask(base, v); print(f'  times {k}: {what:28} squares {r_[0]:4}, cells {r_[1]:2}, named {r_[2]:2}, more net {r_[3]}')
