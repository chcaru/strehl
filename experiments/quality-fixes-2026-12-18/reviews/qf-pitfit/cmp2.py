"""The engine's fold against my own 64-bit form from the page, and what each wrong number does to the author's four lines, held both against his reference and against mine."""
import sys, json, numpy as np, pathlib
W = sys.argv[1]; H = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); d = pathlib.Path(f'G:/strehl-work/qf-pitfit/folds/p3-{W}-pits'); j = json.load(open(d / 'fold.json')); w, h = j['size']; e = np.fromfile(d / 'light-processor.f32', '<f4').reshape(-1, h, w); em = np.fromfile(d / 'pits-processor.f32', '<f4').reshape(h, w)
A = dict(beetle=.18, scarab=.48, dragonfly=.29)[W]; cut = 342 if W == 'dragonfly' else 150; c = (slice(None), *(slice(cut, -cut),) * 2); load = lambda n: np.load(H / f'{W}-{n}.npy'); page, pm, today = load('page'), load('page-mask'), load('today'); moved = np.abs(page - today)[c] > .5
def lines(x, m, y, ym):
    q = np.abs(x - y)[c]; a = np.quantile(q, .99); b1, b2 = np.quantile(q[moved], (.5, .99)); far = 1e4 * (q > 5).mean(); k = np.abs(m - ym)[c[1:]]; k99 = np.quantile(k, .99); off = m[c[1:]].mean() - ym[c[1:]].mean(); f = lambda ok: '' if ok else '*'
    return 'A %.4f%s B %.4f %.4f%s C %.2f%s D %.4f %+.5f%s farthest %.1f' % (a, f(a <= A), b1, b2, f(b1 <= .02 and b2 <= 1), far, f(far <= 1), k99, off, f(k99 <= .05 and abs(off) <= .002), q.max())
print(W, 'A line %.2f; a * marks a line that fails' % A); print('%-24s %s' % ('the engine against mine', lines(e, em, page, pm)))
q = np.abs(e - page); print('engine against mine over 2 DN: %d values of %d; median light there %.0f DN' % ((q[c] > 2).sum(), q[c].size, np.median(page[c][q[c] > 2]) if (q[c] > 2).any() else 0))
for f in sorted(H.glob(f'{W}-*-mask.npy')):
    n = f.name[len(W) + 1:-9]
    if n not in ('page', 'page64'): print('%-24s %s' % (n, lines(load(n), np.load(f), e, em)), flush=True)
