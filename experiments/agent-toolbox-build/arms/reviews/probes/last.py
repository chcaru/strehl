"""The last look: the naming rule of the net, on the merge that a kept window holds (no fold). My two inputs of last time and new ones.
Columns: squares counted more; cells of 12 or more there; named as 'more net'. Every count is also held against the plain count without the rule."""
from rev import *
import bench, cv2
from bench import price
n = sys.argv[1]; w = opened(n).wide
P = sys.modules['bench.price']; N = sys.modules['bench.nets']
TODAY = len(sys.argv) > 2 and sys.argv[2] == 'today'      # else the merge with the net cured, as last time: today's own net grows with the light laid on it
if TODAY: base = np.asarray(w.whole, np.float32)
else: base = np.asarray(bench.arms(w, {'whole': {'STREHL_SITE_LIFT_DETAIL': 'whole'}}, filled_by=w.build, camera=None if w.about.get('noise') else 'ILCE-7CR:100')['whole'].light, np.float32)
p = price(w, base, base.copy()); d = p._w._measured['drawn', 40]; held = p._w._measured['near', 40].held
ins = np.zeros(held.noise.shape, bool); q = d.inside.repeat(20, 0).repeat(20, 1); ins[:q.shape[0], :q.shape[1]] = q
def plain(v): return int(((held.net(v) > 1.) & ins).sum())
own, touched, tally = plain(base), 0, {}
def ask(kind, what, v):
    kind += ' ' + what[:3]
    global touched
    p.worst = {}; p._nets(base, v, d, held); q = p.net; a = q['after'] - q['before']
    if n != 'scarab-1' or TODAY: touched += (q['after'] != plain(v)) + (q['before'] != own)      # proven on the other two runs
    cells = int(((q['cells'] - C0) >= P.NETTED).sum()); named = len(p.worst.get('more net', []))
    t = tally.setdefault(kind, [0, 0, 0]); t[0] += 1; t[1] += cells > 0; t[2] += named > 0
    if kind.startswith('mesh') or named: print(f'{kind:12} {what:62} squares {a:4}, cells {cells:2}, named {named}', flush=True)
p._nets(base, base, d, held); C0 = p.net['cells']
print('=====', n, 'the merge itself: squares', p.net['after'], 'plain count', own, 'cells', int((C0 >= 12).sum()), 'named', len(p.net['left']), p.net['left'])
m0 = held.meshed(base, held.net(base)); k = np.zeros(C0.shape, int); i_, j_ = np.argwhere(m0 & ins).T // 20; np.add.at(k, (i_, j_), 1)
print('cells of 12 or more that are no mesh by the rule:', [(*p.where(*c), int(C0[tuple(c)])) for c in np.argwhere((C0 >= 12) & (k < 12))])
i, j = np.indices(base.shape[:2]); y0, x0 = p._corner[1], p._corner[0]; mid = cv2.GaussianBlur(base, (0, 0), 4); sign = (-1.) ** (i + j); rows = (-1.) ** i; cols = (-1.) ** j
b = cv2.boxFilter(p.judged.astype('f4'), -1, (9, 9)); ci, cj = np.unravel_index((b * p.judged * (C0 < 3)).argmax(), b.shape); ci, cj = ci * 40 + 20, cj * 40 + 20
print('spot', x0 + cj, y0 + ci); near = (np.abs(i - ci) < 150) & (np.abs(j - cj) < 150); r = np.hypot(i - ci, j - cj)
def mesh(what, m, s, much, colour=slice(None)):
    f = np.zeros((*base.shape[:2], 3), 'f4'); f[..., colour] = (m * s * much)[..., None]; ask('mesh', f'{what}, {much:.0%}', base + f * mid)
for W in (4, 6, 8, 10):
    for much in (.08, .16, .3): mesh(f'OLD upright strip {W} px, chequer', near & (j - cj >= 0) & (j - cj < W), sign, much)
for much in (.08, .16, .3):
    mesh('NEW arc 4 px wide, radius 70, chequer', near & (np.abs(r - 70) < 2), sign, much)
    mesh('NEW arc 4 px wide, radius 70, columns', near & (np.abs(r - 70) < 2), cols, much)
    mesh('NEW strip 4 px at 20 degrees, rows', near & (np.abs((j - cj) * .94 - (i - ci) * .342) < 2), rows, much)
    mesh('NEW upright strip 6 px, chequer in red alone', near & (j - cj >= 0) & (j - cj < 6), sign, much, slice(0, 1))
    mesh('NEW lying strip 4 px, columns', near & (i - ci >= 0) & (i - ci < 4), cols, much)
    mesh('NEW spots of mesh 6 px across every 20 px', near & (np.hypot((i - ci) % 20 - 10, (j - cj) % 20 - 10) < 3), sign, much)
    mesh('NEW strip 6 px whose phase turns each 10 px', near & (j - cj >= 0) & (j - cj < 6), sign * (-1.) ** (i // 10), much)
def hard(what, m, k): v = base.copy(); v[m] *= k; ask('hard' + (' x4 up' if k >= 4 else ''), f'{what}, times {k}', v)
for k in (.02, .1, .3, 2., 4., 8.):
    for W in (1, 2, 3, 4, 5, 6, 8, 12):
        for s in (0, 1): hard(f'OLD bar {W} px, moved {s}', near & (j - cj - s >= 0) & (j - cj - s < W), k)
        hard(f'OLD bar {W} px at 45 degrees', near & (np.abs((i - ci) - (j - cj)) < W * .707), k)
        hard(f'OLD bar {W} px at 17 degrees', near & (np.abs((i - ci) * .3 - (j - cj)) < W * .5), k)
    for s in (0, 1):
        for t_ in (0, 1):
            m = (np.abs(i - ci - s) < 40) & (np.abs(j - cj - t_) < 40); hard(f'OLD square moved {s} {t_}', m, k)
            v = base.copy(); v[m] += 300 * k; ask('hard' + (' x4 up' if k >= 4 else ''), f'OLD square plus {300 * k:g} DN, moved {s} {t_}', v)
    for R in (2, 3, 4, 6, 10, 20): hard(f'OLD disc {R}', r < R, k); hard(f'OLD ring {R}', (r < R + 3) & (r >= R), k)
    for W in (2, 3, 5):
        kind = lambda w_: f'NEW {w_} {W} px'
        hard(kind('two bars side by side, between them'), near & ((np.abs(j - cj) < W) | (np.abs(j - cj - 3 * W) < W)), k)
        hard(kind('a comb, on and off, each'), near & (np.abs(i - ci) < 20) & (((j - cj) // W) % 2 == 0), k)
        hard(kind('a zigzag bar'), near & (np.abs((j - cj) - np.abs((i - ci) % 24 - 12)) < W), k)
        hard(kind('a cross'), near & ((np.abs(j - cj) < W) | (np.abs(i - ci) < W)), k)
print('inputs, with 12 squares in a cell, named:', tally, '| counts that the rule touched:', touched)
