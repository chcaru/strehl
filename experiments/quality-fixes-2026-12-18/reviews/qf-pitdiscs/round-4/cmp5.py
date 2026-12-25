import sys, numpy as np, json; import last5 as l
W = sys.argv[1]; s = l.St(W); R = 'G:/strehl-work/qf-pitdiscs/ref/'; import bench, pathlib; w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W)
for name, kw, ref in (('today', None, '-today'), ('reviewed', dict(A=False, B=False, C='old', D=False), '-q3'), ('round 4', {}, '-q3-r4'), ('MUST DIFFER: no A', dict(A=False), '-q3-r4'), ('no B', dict(B=False), '-q3-r4'), ('C once, not twice', dict(C=1.), '-q3-r4'), ('no D', dict(D=False), '-q3-r4')):
    if kw is None: x, M = s.today, None
    else: x, M, _ = l.make(s, **kw)
    if not name.startswith(('MUST', 'no', 'C')): np.save(l.H / f'out/{W}-mine-{name.replace(" ", "")}.npy', x.astype('f4')); M is not None and np.save(l.H / f'out/{W}-mine-{name.replace(" ", "")}-mask.npy', M.astype('f4'))
    y = up(x) if (up := getattr(w, 'upright', None)) and False else x
    r = np.load(R + W + ref + '.npy'); SL = ((0, 6, 8, 10), (4, 1, 2, 11), (5, 7, 9, 3))
    from orient import upright; y = upright(w, x); d = abs(y - r)[300:-300, 300:-300]; print('%s %-20s against %-7s: 99 %% within %.4f DN; over 2 DN %d, over 5 DN %d of %d; farthest %.1f' % (W, name, ref, np.quantile(d, .99), (d > 2).sum(), (d > 5).sum(), d.size, d.max()), '' if M is None else '| acts on %.3f' % (M > 0).mean(), flush=True)
    if M is not None and not name.startswith(('MUST', 'no', 'C')): q = np.load(R + W + ref + '-mask.npy'); print('      mask', q.shape, M.shape, 'farthest', abs(q - M).max(), '99 %', np.quantile(abs(q - M), .99))
