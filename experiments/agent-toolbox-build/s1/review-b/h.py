"""`why` and `lost` against arrays of my own. python h.py lost | why (why folds: under the lock)"""
import sys, numpy as np, bench, pathlib; from bench.render import held
H = pathlib.Path('G:/strehl-work/tb-review-s1b'); op = lambda n: bench.Window(H / 'store' / n, H / 'bin/strehl-merged.exe', H / 'store'); REC = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
if sys.argv[1] == 'lost':
    for n in sys.argv[3:]:
        w = op(n); print('=====', n, w.shape, w.numbers[0], w.numbers[-1], 'recipe', w.recipe, 'stack', bool(w.stack)); rng = np.random.default_rng(3); same = near = 0; ans = {}
        X, Y = w.where(0, 0)
        for q in range(int(sys.argv[2])):
            x, y = X + int(rng.integers(60, w.shape[1] - 60)), Y + int(rng.integers(60, w.shape[0] - 60)); f = bench.lost(w, (x, y), size=96, shots=False); ans[f.answer] = ans.get(f.answer, 0) + 1
            if q < 2: print(f)
            # by hand: the plane with the most detail of 3 to 8 px in light bent by a square root, in the middle 96 px
            from scipy import ndimage as nd; i, j = y - Y, x - X; best = []
            for k in range(len(w.planes)):
                p = np.sqrt(np.maximum(np.asarray(w.planes[k])[i - 58:i + 58, j - 58:j + 58, 1].astype(float), 0) + 4.5); b = (nd.gaussian_filter(p, 1) - nd.gaussian_filter(p, 2))[10:-10, 10:-10]; best.append(b.var())
            d = abs(w.numbers[int(np.argmax(best))] - f.sharpest); same += d == 0; near += d <= 1
        print(n, 'of', sys.argv[2], 'places by lot: the sharpest plane the same as by hand', same, 'within 1', near, ans)
    for kw in (dict(stack='x'), dict(map='x'), dict(turn=1)):
        try: bench.lost(w, (x, y), shots=False, **kw)
        except Exception as e: print(kw, '->', type(e).__name__, e)
else:
    w = op('beetle'); print(w.shape, w.recipe, w.numbers[:3])
    with held('why on the kept window beetle, four folds', 12):
        try: w.why(4940, 3578)
        except Exception as e: print('without filled_by:', type(e).__name__, str(e)[:300])
        x, y = [int(v) for v in w.where(w.shape[0] // 2, w.shape[1] // 2)]
        for rec in (None, REC):
            a = bench.why(w, x, y, rec, filled_by=w.build); print('-----', rec); print(a); f = w._told[0]; c = [np.asarray(v) for v in f.chosen if v is not None]; print('mixed (0.05 to 0.95) at each size:', ['%.2f' % ((v > .05) & (v < .95)).mean() for v in c]); print('chosen here:', ['%.2f' % v[w.shape[0] // 2, w.shape[1] // 2] for v in c]); print('took', a.took); print('values', a.values.shape, 'light', a.light, 'w.whole', w.whole[w.shape[0] // 2, w.shape[1] // 2])
