"""The engine's folds against my own arrays of round 3, upright, 300 px inside the cut edges, by the author's four lines; then the five places of the scarab."""
import json, numpy as np, pathlib
F = pathlib.Path('G:/strehl-work/qf-pitfit/folds'); R = pathlib.Path('G:/strehl-work/qf-review-pitdiscs-3/run'); A = dict(beetle=.18, scarab=.48)
def up(d, on='processor'):
    j = json.load(open(d / 'fold.json')); w, h = j['size']; p = np.fromfile(d / f'light-{on}.f32', '<f4').reshape(-1, h, w); o = np.empty((2 * h, 2 * w, 3), np.float32)
    for x, (dx, dy, c) in zip(p, j['sites']): o[dy::2, dx::2, c] = x
    return np.rot90(o), np.fromfile(d / 'pits-processor.f32', '<f4').reshape(h, w) if (d / 'pits-processor.f32').exists() else None
if __name__ == '__main__':
    c = (slice(300, -300),) * 2; cm = (slice(150, -150),) * 2; Y = lambda a: a @ np.array([.25, .5, .25])
    for s in ('beetle', 'scarab'):
        a, m = up(F / f'p3-{s}-pits'); t, _ = up(F / f'p3-{s}-today'); v = np.load(R / s / 'out/v-Q3.npy', mmap_mode='r'); q = np.load(R / s / 'out/m-Q3.npy'); ref = np.load(f'G:/strehl-work/qf-pitdiscs/ref/{s}-today.npy', mmap_mode='r')
        moved = np.abs(v[c] - t[c]) > .5
        for n, x, y in (('the form', a, v), ('today', t, ref), ('today against the form: must fail', t, v)):
            d = np.abs(x[c] - y[c]); print(s, n, 'median %.4f, A %.3f (line %.2f), B %.4f and %.3f, C %.2f in 10,000, farthest %.2f' % (np.median(d), np.quantile(d, .99), A[s], *np.quantile(d[moved], (.5, .99)), 1e4 * (d > 5).mean(), d.max()))
        e = np.abs(m[cm] - q[cm]); print(s, 'mask 99 %% %.4f farthest %.3f means %.5f %.5f' % (np.quantile(e, .99), e.max(), m[cm].mean(), q[cm].mean()), flush=True)
    for x, y in ((3950, 3940), (4484, 5320), (4371, 4937), (4290, 4640), (4500, 4720)):
        i, j = y - 3916, x - 3584; b = (slice(max(i - 12, 0), i + 12), slice(j - 12, j + 12)); print((x, y), 'today -> form, engine: %.0f -> %.0f; my replay: %.0f; farthest apart %.3f DN; spread inside today %.0f engine %.0f replay %.0f' % (Y(t[b]).mean(), Y(a[b]).mean(), Y(v[b]).mean(), np.abs(a[b] - v[b]).max(), Y(t[b]).std(), Y(a[b]).std(), Y(np.asarray(v[b])).std()))
