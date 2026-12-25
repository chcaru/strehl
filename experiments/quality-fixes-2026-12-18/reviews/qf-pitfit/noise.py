"""What the merge's own noise model says a site spreads by, plane by plane, against the 1.8 + 0.4 v of the mask."""
import sys, json, pathlib, numpy as np, bench, importlib; B = importlib.import_module('bench.replay')
for W in sys.argv[1:]:
    w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; j = json.load(open(f'G:/strehl-work/tb3-window/store3/{W}/window.json')); fr = j['frames']; n = len(fr)
    print(W, 'keys of a plane:', [k for k in fr[0]], {k: v for k, v in fr[0].items() if k not in ('blocks', 'beta')} )
    R = []
    for q in sorted({round(i * (n - 1) / 24) for i in range(25)}):
        d = w._read(q); l = .5 * (d[1] + d[2]); v = d[-1]; ok = v > 0; x, y = l[ok].astype(float), v[ok].astype(float); g = [(x > lo) & (x < 1.3 * lo) for lo in (30, 100, 300, 1000, 3000, 10000, 30000)]
        R.append([np.median(y[(x > -5) & (x < 5)]) if ((x > -5) & (x < 5)).sum() > 50 else np.nan] + [np.median(y[s] / x[s]) if s.sum() > 50 else np.nan for s in g] + [(~ok).mean()])
    R = np.array(R); f = lambda a: ' '.join('%8.4f' % z for z in a); print('   variance of the luma near 0 DN, then variance / light at 30 100 300 1k 3k 10k 30k DN, then share with no variance'); print('   median', f(np.nanmedian(R, 0))); print('   least ', f(np.nanmin(R, 0))); print('   most  ', f(np.nanmax(R, 0)), flush=True)
