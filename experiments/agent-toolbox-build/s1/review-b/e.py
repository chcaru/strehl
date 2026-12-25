"""(e) What fools each: the page's own input and its twin without the fooling part, then one more of mine. Made planes, no engine."""
import sys, importlib.util, numpy as np, tempfile, pathlib, json
S = 'C:/strehl-scratch/impl/wt/tb-review-s1b/scripts/'; sys.path.insert(0, S); sp = importlib.util.spec_from_file_location('t', S + 'test-bench-measure.py'); T = importlib.util.module_from_spec(sp); sp.loader.exec_module(T)
import bench; from bench.detail import blur
Stack, col, K = T.Stack, T.colour, T.SHARP; med = lambda t: 'strength %.2f alike %.2f, sure %.2f, plane %d' % (np.median(t.strength), np.median(t.alike), t.sure.mean(), np.median(t.plane))
lot = np.random.default_rng(6); crisp = blur(lot.standard_normal((T.SIDE, T.SIDE)), 1); crisp /= crisp.std()
print('TEXTURE'); 
for add in (0, 60, 100, 200): w = Stack(lambda k: add + 60 * crisp if k in (11, 12) else 0); print('  crisp glint pattern on planes 11, 12, adding %3d DN of light to 200; picture = plane 11:' % add, med(bench.texture(w, w.planes[11])), '| plane=46:', med(bench.texture(w, w.planes[11], plane=46)))
w = Stack(); print('  mine: the sharp plane under a smooth veil of 400 DN:', med(bench.texture(w, w.planes[K] + 400)), '| foreign %.2f' % bench.foreign(w, w.planes[K] + 400).share)
print('  mine: the sharp plane with half of its detail at 8 px and over gone:', med(bench.texture(w, w.planes[K] - .9 * (col(blur(w.planes[K][..., 1], 4)) - 200))))
print('  noise on a blurred plane:', med(bench.texture(w, w.planes[K + 3] + 90 * col(lot.standard_normal(w.shape)))))
print('FOREIGN'); spot = np.zeros((T.SIDE,) * 2); spot[80:120, 60:100] = 400
for q in (K + 3, None): w = Stack(lambda k: spot if k == q else 0); print('  blurred glint %s: share %.4f' % ('in near plane too' if q else 'in no plane', bench.foreign(w, w.planes[K] + col(spot)).share))
w = Stack()
for f in (1.1, 1.19, 1.3, 1.6): v = w.planes[K].copy(); v[80:120, 60:100] *= f; print('  light times %.2f: found in %.2f of the patch' % (f, (bench.foreign(w, v).over[84:116, 64:96] > 0).mean()))
v = w.planes[K].copy(); v[80:120, 60:100] = 90; f = bench.foreign(w, v); t = bench.texture(w, v); print('  mine: a flat dark disc, darker than every plane: share %.4f; texture there strength %.2f' % (f.share, t.strength[4, 3]))
print('SEAM'); m = np.zeros(w.shape); m[60:180, 50:170] = 1; L = w.planes[K]; st = lambda *a, **k: bench.seam(*a, **k)
print('  8 %% planted:', st(L * (1 + .08 * m[..., None]), m, L)); r = L * (1 + .08 * m[..., None]); print('  the reference has it too:', st(r, m, r))
for s in (1, 2, 3, 6, 12): q = blur(m, s); print('  soft, sigma %d: median %.3f' % (s, np.median(st(L * (1 + .08 * q[..., None]), m, L).step)))
g = L.copy(); g[::8, ::8] = 9000; print('  glints beside every piece:', st(g * (1 + .08 * m[..., None]), m, g))
D = L * .02; print('  mine: the same step where the light is under 5 DN:', st(D * (1 + .5 * m[..., None]), m, D))
h = np.zeros(w.shape); h[::12, ::12] = 1; h[1::12, ::12] = 1; h[::12, 1::12] = 1; print('  mine: a mask of small spots, 8 times as bright:', st(L * (1 + 7 * h[..., None]) * .2, h, L * .2))
alt = m * np.where((np.indices(w.shape).sum(0) // 32) % 2, 1, -1); print('  mine: brighter and darker by turns, 8 %%:', st(L * (1 + .08 * alt[..., None]), m, L))
print('BLIND'); n = {'left': 0, 'right': 0}; bad = 0; tw = 0
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    w = Stack(); w.shape = (900, 900); w.store = pathlib.Path(d); a = (100 + 20 * lot.random((900, 900, 3))).astype('f4'); b = a.copy(); b[:450] += 60
    import cv2
    for i in range(200):
        s = bench.blind(w, {'old': a, 'new': b}, rows=4, size=32); key = json.loads((w.store / 'keys' / (s.folder.name + '.json')).read_text())
        for r in key:
            im = cv2.imread(s.files[r['row'] - 1])[..., ::-1].astype(float); c = im[32:64]; l, q = c[:, 8:40].mean(), c[:, 48:80].mean(); up = r['y'] - 2000 < 450
            if abs(r['y'] - 2450) < 20: continue
            want = 0 if not up or r['left'] == r['right'] else 1 if r['left'] == 'new' else -1; got = 0 if abs(l - q) < 3 else np.sign(l - q); bad += want != got
            if r['left'] != r['right']: n['left' if r['left'] == 'new' else 'right'] += 1
            else: tw += 1
    print('  200 sheets: new stands left %d, right %d (3 spreads: %.0f); twice-rows %d; rows whose picture is not what the key says: %d' % (n['left'], n['right'], 3 * np.sqrt(sum(n.values())) / 2, tw, bad))
    s = bench.blind(w, {'old': a, 'new': b}, rows=8, size=32); key = json.loads((w.store / 'keys' / (s.folder.name + '.json')).read_text()); pick = lambda want: {r['row']: 'left' if r['left'] == want else 'right' for r in key}; print('  who picks new:', s.score(pick('new')).wins, '| files in the sheet folder:', sorted(p.name for p in s.folder.iterdir())[-2:], '| the sheet tells the key path:', 'key' in (s.folder / 'sheet.json').read_text())
    s = bench.blind(w, {'old': a, 'new': b}, rows=8, size=32); key = json.loads((w.store / 'keys' / (s.folder.name + '.json')).read_text()); r = s.score(pick('old')); print('  answers swapped:', r.wins, 'chance %.3f' % r.chance)
    c = a.copy(); c[:40, :40] += 60; s = bench.blind(w, {'old': a, 'new': c}, rows=8, size=32); key = json.loads((w.store / 'keys' / (s.folder.name + '.json')).read_text()); print('  mine: a change in one corner of 40 px: of the rows of two pictures, %d show no difference at all and are counted' % sum(r['left'] != r['right'] and not (r['x'] - 1000 < 60 and r['y'] - 2000 < 60) for r in key), 'of', sum(r['left'] != r['right'] for r in key))
