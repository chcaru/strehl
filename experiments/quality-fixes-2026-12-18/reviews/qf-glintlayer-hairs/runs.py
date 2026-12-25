"""The same lines px by px: is a SHORT piece of a line cut where the glint stands? A line's median can hide it.  python runs.py scarab beetle dragonfly
A px is cut when the first master holds half of the line's own plane there and the second less than half of the first; won is the same the other way round. A piece: 4 px or more, joined.  Core: the engine's core dump, or 2 px from it."""
import sys, json, pathlib, numpy as np, cv2, bench, thin_k as t; from orient import AT; from scipy import ndimage as nd
O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); D = dict(scarab='gs', dragonfly='dfly', beetle='sternA', cross='gs')
def prof(v, o):
    a = np.array(o['px']); y0, x0 = np.maximum(a.min(0) - 12, 0); y1, x1 = a.max(0) + 13; c = np.ascontiguousarray(v[y0:y1, x0:x1, 1]).astype(np.float32); a = a - [y0, x0]; k = np.array(o['way']); r = o['sign'] * np.stack([cv2.filter2D(c, -1, q) for q in t.K]); return np.maximum.reduce([r[k, np.clip(a[:, 0] + dy, 0, c.shape[0] - 1), np.clip(a[:, 1] + dx, 0, c.shape[1] - 1)] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
def piece(o, bad):
    if bad.sum() < 4: return 0, None
    a = np.array(o['px']); b = a.min(0) - 1; g = np.zeros(a.max(0) - b + 2, bool); g[tuple((a[bad] - b).T)] = True; l, n = nd.label(g, np.ones((3, 3))); s = np.bincount(l.ravel())[1:]; k = s.argmax() + 1; e = np.argwhere(l == k); return int(max(np.ptp(e, axis=0)) + 1), (e.mean(0) + b).round().astype(int)
for W in sys.argv[1:]:
    T = json.load(open(O / f'{W}-told.json')); X, Y = AT['scarab' if W == 'cross' else W]; w = __import__('plant').planted(W) if W == 'cross' else bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; h, wd = w.shape; V = {n: np.load(O / f'{W}-m-{n}.npy', mmap_mode='r') for n in ('off', 'on', 'ring')}
    C = np.memmap(f'G:/strehl-work/qf-glintring/dump/{D[W]}-core.f32', np.float32, 'r').reshape(3168, 4752); c = np.rot90(np.asarray(C[X // 2:(X + wd) // 2, 4752 - (Y + h) // 2:4752 - Y // 2])).repeat(2, 0).repeat(2, 1); core = cv2.dilate((c > .5).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; last = -1
    for o in T:
        if o['plane'] != last: last = o['plane']; p = np.asarray(w.planes[last])
        s = np.maximum(prof(p, o), 1e-3); q = {n: prof(v, o) / s for n, v in V.items()}; o['core'] = int(core[tuple(np.array(o['px']).T)].sum()); z = core[tuple(np.array(o['px']).T)]
        for n in ('on', 'ring'): o['cut_' + n], o['cutat_' + n] = [x if not isinstance(x, np.ndarray) else x.tolist() for x in piece(o, (q['off'] >= .5) & (q[n] < .5 * q['off']))]; o['won_' + n] = piece(o, (q[n] >= .5) & (q['off'] < .5 * q[n]))[0]
        o['incore'] = {n: float(np.median(x[z])) for n, x in q.items()} if z.sum() >= 4 else None
    json.dump(T, open(O / f'{W}-runs.json', 'w')); print(W, len(T), 'lines; core share of the window %.4f' % core.mean())
    for sg in (1, -1):
        for a, U in (('all', [o for o in T if o['sign'] == sg]), ('on a core, 4 px or more', [o for o in T if o['sign'] == sg and o['core'] >= 4]), ('on a core, and runs on outside the mask', [o for o in T if o['sign'] == sg and o['core'] >= 4 and o['kind'] != 'within'])):
            if not U: continue
            q = [o['incore'] for o in U if o['incore']]; f = [x for x in q if x['off'] >= .5]
            print('  %-4s %-40s %4d | a piece of 4 px or more cut: on %3d, ring %3d; won: on %3d, ring %3d | in the core: off holds %d, on %d, ring %d; cut under half of off: on %d, ring %d' % ('lit' if sg > 0 else 'dark', a, len(U), *[sum(o[k] >= 4 for o in U) for k in ('cut_on', 'cut_ring', 'won_on', 'won_ring')], len(f), sum(x['on'] >= .5 for x in q), sum(x['ring'] >= .5 for x in q), sum(x['on'] < .5 * x['off'] for x in f), sum(x['ring'] < .5 * x['off'] for x in f)))
    U = sorted([(o['cut_on'], i) for i, o in enumerate(T) if o['cut_on'] >= 4], reverse=True); print('  cut pieces, on (number: x,y of the piece, px, plane, glint, kind):', ' '.join('%d:%d,%d,%dpx,%d,g%d,%s%s' % (i, X + T[i]['cutat_on'][1], Y + T[i]['cutat_on'][0], n, T[i]['plane'], T[i]['glint'], 'b' if T[i]['sign'] > 0 else 'd', T[i]['kind'][0]) for n, i in U[:45]), flush=True)
