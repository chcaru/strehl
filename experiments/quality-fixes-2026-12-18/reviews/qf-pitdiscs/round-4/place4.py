"""3950,3940 (and the four others): what of the sharp plane's grain each part of the form loses. The box and the measure are the lane's (detail of .8 to 3 px blur; bright px left out).   python place4.py"""
import numpy as np, cv2, last5 as l, bench, pathlib, importlib; from orient import upright, grid, SITES; B = importlib.import_module('bench.replay')
s = l.St('scarab'); w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3/scarab')).wide; X, Y = 3584, 3916; G = lambda v, q: cv2.GaussianBlur(v, (0, 0), q, borderType=cv2.BORDER_REPLICATE); fine = lambda v: G(v, .8) - G(v, 3)
BOX = {(3950, 3940): (142, 3942, 3928, 18, 22), (4484, 5320): (124, 4485, 5301, 15, 22), (4371, 4937): (131, 4362, 4926, 20, 18), (4290, 4640): (134, 4305, 4639, 10, 10), (4500, 4720): (126, 4471, 4720, 24, 31)}
U = lambda x: upright(w, x); r4, m, L4 = l.make(s); raw4 = l.total(L4); V = {'today': U(s.today), 'reviewed': U(l.make(s, A=0, B=0, C='old', D=0)[0]), 'round 4': U(r4), 'round 4 before the clamp': U(raw4), 'C once': U(l.make(s, C=1.)[0]), 'no C': U(l.make(s, C='none')[0])}
one = np.ones_like(m); V['everywhere (m = 1)'] = U(l.make(s, m=one)[0]); V['everywhere, before the clamp'] = U(l.total(l.make(s, m=one)[2])); V['everywhere, no C, before the clamp'] = U(l.total(l.make(s, m=one, C='none')[2])); L = [x.copy() for x in s.level]; mk = one
full = [s.new[k] for k in range(4)] + s.level[4:]; V['new levels, their own differences at all sizes'] = U(l.total(full))
new_, s.new = s.new, [s.mean[k] + (a - s.mean[k]) / np.maximum(s.g(f'chosen{k}'), 1e-3) for k, a in enumerate(s.new)]; V['m = 1, without the averaging gate'] = U(l.total(l.make(s, m=one)[2])); s.new = new_
for (x, y), (k, x0, y0, wd, hg) in BOX.items():
    b = np.s_[y0 - Y:y0 - Y + hg, x0 - X:x0 - X + wd]; p = np.asarray(w.planes[k])[..., 1].astype('f4').copy(); g = fine(p)[b]; KP = (G(p, 1)[b] < 1.6 * np.median(p[b])) & (abs(g) < .5 * max(np.median(p[b]), 20))
    def told(v):
        f = fine(np.ascontiguousarray(v[..., 1].astype('f4'))); best = (-9, 0)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1): u = f[b[0].start + i:b[0].stop + i, b[1].start + j:b[1].stop + j][KP]; best = max(best, (np.corrcoef(u, g[KP])[0, 1], u.std() / g[KP].std()))
        return '%.2f/%.2f' % best[::-1]
    print('\n%d,%d plane %d | mask %.2f | the averaging gate chooses at 2 4 8 16 px %s | grain of the plane %.1f DN' % (x, y, k, np.median(grid(m)[b]), [round(float(np.median(np.rot90(s.g(f'chosen{q}')).repeat(2 << q, 0).repeat(2 << q, 1)[b])), 2) for q in range(4)], g[KP].std()))
    for n, v in V.items(): print('    %-48s %s' % (n, told(v)))
    # the sharp plane itself, put through parts of the form
    lift = B.lifted(w._read(k)[:-1]); gg = B.gaussian(lift, 7); dl = [gg[q] - B.expand(gg[q + 1], s.sh[q]) for q in range(7)] + [gg[7]]; Q = lambda LL: told(U(l.total(LL)))
    print('    %-48s %s' % ('the plane itself', Q(dl)))
    x_ = [d.copy() for d in dl]; [x_[q].__setitem__(l.DD, s.mean[q][l.DD]) for q in range(1, 8)]; print('    %-48s %s' % ('the plane, differences from the mean from 4 px on', Q(x_)))
    x_[0][l.DD] = s.mean[0][l.DD] + l.fine_diff(x_[0][l.DD] - s.mean[0][l.DD], 'r4'); print('    %-48s %s' % ('  and change C', Q(x_)))
    for q in range(4): e = [d.copy() for d in dl]; e[q] = s.new[q]; print('    %-48s %s' % ('the plane, its %d px size from the form' % (2 << q), Q(e)))
    e = s.new[:4] + dl[4:]; print('    %-48s %s' % ('the form\'s four sizes, the plane\'s rest', Q(e))); e = dl[:4] + s.level[4:]; print('    %-48s %s' % ('the plane\'s four sizes, the rest from today', Q(e)), flush=True)
    for kk in (k - 2, k - 1, k + 1, k + 2): print('    plane %d: %s' % (kk, told(np.asarray(w.planes[kk]))), end='')
    print()
