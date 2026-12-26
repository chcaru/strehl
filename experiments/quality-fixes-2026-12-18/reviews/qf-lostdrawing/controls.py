"""B. Can grain, or the edge of a blurred disc, read as drawing BACK in extent.py?   python -B controls.py <subject>
At today's lost cells, today's picture gets something added or put in its place, and the same rule (0.8 kept and alike 0.8) is asked. Must stay near nought: grain of one shot, grain twice as
strong, planes 12 and 20 off in place of the picture. Must come back: the pair's own mean. Then the dark flats: for every inner strong cell under 60 DN that gains over 1.2 times in spread with
two reads, is what was added shared by the best pair (each plane alone)? GRAIN of plane q would be like q and not like q+1."""
import runpy, sys
n = sys.argv[1]; sys.argv = ["extent.py", n, "pits"]; G = runpy.run_path("extent.py"); globals().update({k: v for k, v in G.items() if not k.startswith('__')})
lost = R & (kt < .5); rng = np.random.default_rng(9)
def back(b): return 100 * ((kept(b) >= .8) & (alike(b) >= .8))[lost].mean(), np.median(kept(b)[lost])
grain = band(rng.standard_normal((HH, WW)).astype('f4')); sd = np.sqrt(lit)
out = {'today': bt, 'today + one shot\'s grain': bt + cells(grain) * sd, 'today + grain x 2': bt + 2 * cells(grain) * sd, 'the pair\'s mean': (pa + pb) / 2, 'one plane of the pair alone': pa}
for off in (-20, -12, 12, 20):
    v = np.zeros_like(bt)
    for k in range(N):
        s = lost & (np.clip(q + off, 0, N - 1) == k)
        if s.any(): v[s] = cells(band(plane(n, k, (1,))[..., 0]))[s]
    out['plane %+d in its place' % off] = v
for k, v in out.items(): print('  %-32s back %.0f %%, middle kept %.2f' % (k, *back(v)), flush=True)
bp = cells(band(full(arm(n, 'pits')[..., 1]))); sp = lambda b: np.sqrt((b * b).mean(-1)); dark = inside & (np.median(cells(full(arm(n, 'today')[..., 1])), -1) < 60); gain = sp(bp) / np.maximum(sp(bt), 1e-6)
flat = dark & (top < np.quantile(top[dark], .1)); add = bp - bt; c = lambda a, b: (a * b).sum(-1) / np.sqrt((a * a).sum(-1) * (b * b).sum(-1) + 1e-9); one, two = c(add, pa), c(add, pb)
print('  dark cells %d; the tenth with least drawing %d: spread of two reads over today, middle %.2f; over a single plane %.2f; what was added, likeness with plane q %.2f, with q+1 %.2f, the two planes with each other %.2f' % (dark.sum(), flat.sum(), np.median(gain[flat]), np.median((sp(bp) / sp(pa))[flat]), np.median(one[flat]), np.median(two[flat]), np.median(c(pa, pb)[flat])))
w = flat & (gain > 1.2); print('  of them gain over 1.2: %d; added part like BOTH planes at 0.3 or more %d; like one only %d; top of the drawing over noise, middle %.1f' % (w.sum(), (w & (one > .3) & (two > .3)).sum(), (w & ((one > .3) != (two > .3))).sum(), np.median(top[w]) if w.any() else 0))
print('  examples: ' + ' '.join('%d,%d(x%.1f)' % (cx[a, b] + x0, cy[a, b] + y0, gain[a, b]) for a, b in np.argwhere(w)[::max(1, w.sum() // 6)][:7]))
