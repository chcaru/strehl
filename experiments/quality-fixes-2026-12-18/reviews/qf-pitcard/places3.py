"""(e) The three places the lane did not judge, on folds of the WHOLE window (no 256 px left out).   python -B places3.py fold | look
Fixed before any was seen: beside the sharp kept plane, today and the arm; strength (spread of blur 1 less blur 4 px over the plane's) and likeness in 32 px, and the slope of my measure in 40 px.
Limits: 3950,3940 lies 24 px from the cut, so a 40 px cell just fits and all light from beyond is missing in both arms; 3889,5698 and 1824,3471 are farther in; under 500 px none is a whole render's proof."""
from lib import *
import bench, tifffile
P = {'scarab': [(3950, 3940), (3889, 5698)], 'dragonfly': [(1824, 3471)]}       # judged on the WHOLE masters (unset, cure), which have no cut edge; the shots are the kept window's
if sys.argv[1] == 'fold':
    from jobs import held, MINE
    with held('whole windows', short=False):
        for n in P:
            w = bench.Window(KEPT / n, MINE, HOME, 1)
            for a, s in (('today', {}), ('card', CHOSEN[n])): np.save(OUT / n / ('all-%s.npy' % a), bench.fold(w, s, on='card', filled_by=w.build).light); print(n, a, flush=True)
else:
    gb = lambda a, s: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), s); f4 = lambda g: gb(g, 1.) - gb(g, 4.); mine = lambda g: gb(g, .8) - gb(g, 2.5)
    for n in P:
        x0, y0, WW, HH = frame(n); back = np.linalg.inv(matrix(n).astype('f8')).astype('f4'); T, C = ((np.rot90(tifffile.memmap('G:/strehl-work/qf-pitcard/whole/%s-%s/master.tiff' % (n, a), mode='r'))[y0:y0 + HH, x0:x0 + WW] @ back) for a in ('unset', 'cure')); print(n, 'window at', x0, y0, WW, HH, 'fold', T.shape); N = len(numbers(n)); best = {p: (-1,) for p in P[n]}; last = {}
        for k in range(N):
            g = plane(n, k, (1,))[..., 0]
            for p in P[n]:
                h = 20; s = np.s_[max(p[1] - y0 - 60, 0):p[1] - y0 + 60, max(p[0] - x0 - 60, 0):p[0] - x0 + 60]; i = np.s_[p[1] - y0 - s[0].start - h:p[1] - y0 - s[0].start + h, p[0] - x0 - s[1].start - h:p[0] - x0 - s[1].start + h]
                b = mine(g[s])[i] / np.sqrt(1.8 + .4 * max(np.median(g[s][i]), 0)); e = float((b * last[p]).mean()) if p in last else 0
                if e > best[p][0]: best[p] = (e, k - 1, s, i)
                last[p] = b
        for p, (e, k, s, i) in best.items():
            a, b = (plane(n, q, (1,))[..., 0][s] for q in (k, k + 1)); A, B = mine(a)[i], mine(b)[i]; row = [np.asarray(plane(n, k)[s])]
            for name, v in (('unset', T), ('cure', C)):
                g = np.asarray(v[..., 1][s]); m, l, r = mine(g)[i], f4(g)[i], f4(a)[i]; row.append(np.asarray(v[s])); print('%s %d,%d %-6s plane %d: strength %.2f, likeness %.2f, slope kept %.2f, light %.0f DN against %.0f; pair shares %.2f' % (n, *p, name, numbers(n)[k], l.std() / r.std(), np.corrcoef(l.ravel(), r.ravel())[0, 1], (m * (A + B)).sum() / 2 / (A * B).sum(), np.median(g[i]), np.median(a[i]), (A * B).sum() / np.sqrt((A * A).sum() * (B * B).sum())), flush=True)
            top = np.percentile(row[0], 99.5); im = np.hstack([np.pad((255 * np.clip(np.maximum(v, 0) / top, 0, 1) ** (1 / 2.2)).astype('u1').repeat(3, 0).repeat(3, 1), ((0, 0), (0, 6), (0, 0))) for v in row]); cv2.imwrite(str(OUT / ('place-%s-%d-%d.png' % (n, *p))), im[..., ::-1])
