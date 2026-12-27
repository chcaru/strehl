"""breadth.py, more edges: is a net that is long and thin named, and is a hard edge kept out? The SHIPPED `_nets`, on a real place, with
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
print('more hard edges, to have one NAMED: slots and bars of 3 to 12 px, squares and added light, steps of many sizes; only those with 12 squares or a name')
near = (np.abs(i - ci) < 150) & (np.abs(j - cj) < 150); tried = 0
def show(what, v):
    global tried; tried += 1; r_ = ask(base, v)
    if r_[0] >= 12 or r_[2]: print(f'  {what:60} squares {r_[0]:4}, cells {r_[1]:2}, named {r_[2]:2}, more net {r_[3]}', p.net['left'][:2])
for k in (.02, .1, .3, 2., 4., 8.):
    for W in (1, 2, 3, 4, 5, 6, 8, 12):
        for s in (0, 1):
            m = near & (j - cj - s >= 0) & (j - cj - s < W); v = base.copy(); v[m] *= k; show(f'bar times {k}, {W} px wide, moved {s}', v)
        m = near & (np.abs((i - ci) - (j - cj)) < W * .707); v = base.copy(); v[m] *= k; show(f'bar at 45 degrees times {k}, {W} px wide', v)
        m = near & (np.abs((i - ci) * .3 - (j - cj)) < W * .5); v = base.copy(); v[m] *= k; show(f'bar at 17 degrees times {k}, {W} px wide', v)
    for s in (0, 1):
        for t_ in (0, 1):
            m = (np.abs(i - ci - s) < 40) & (np.abs(j - cj - t_) < 40); v = base.copy(); v[m] *= k; show(f'square times {k}, moved {s} {t_}', v)
            v = base.copy(); v[m] += 300 * k; show(f'square plus {300 * k:g} DN, moved {s} {t_}', v)
    r = np.hypot(i - ci, j - cj)
    for R in (2, 3, 4, 6, 10, 20):
        v = base.copy(); v[r < R] *= k; show(f'disc times {k}, radius {R}', v)
        v = base.copy(); v[(r < R + 3) & (r >= R)] *= k; show(f'ring times {k}, radius {R}, 3 px wide', v)
print('tried', tried)
