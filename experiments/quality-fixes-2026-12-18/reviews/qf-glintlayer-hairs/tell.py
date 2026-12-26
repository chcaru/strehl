"""What each finished master keeps of the lines, over the line's own plane, in the mask and (as a control) on the same lines' px outside it.  python tell.py scarab beetle dragonfly"""
import sys, json, pathlib, numpy as np, cv2, bench, thin_k as t; from orient import AT
O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out')
def part(v, o, keep):
    a = np.array(o['px']); y0, x0 = np.maximum(a.min(0) - 12, 0); y1, x1 = a.max(0) + 13; c = np.ascontiguousarray(v[y0:y1, x0:x1, 1]).astype(np.float32); a = (a - [y0, x0])[keep]; k = np.array(o['way'])[keep]
    r = o['sign'] * np.stack([cv2.filter2D(c, -1, q) for q in t.K]); g = lambda dy, dx: np.median(r[k, np.clip(a[:, 0] + dy, 0, c.shape[0] - 1), np.clip(a[:, 1] + dx, 0, c.shape[1] - 1)]); return max(g(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
def kind(o, m):
    a = np.array(o['px'], float); v = m[tuple(np.array(o['px']).T)]; d = np.linalg.svd(a - a.mean(0), full_matrices=False)[2][0]; u = a @ d; i = u[v > .5]; f = u[v < .05]
    return 'crosses' if (f < i.min()).sum() >= 4 and (f > i.max()).sum() >= 4 else 'runs in' if len(f) >= 6 else 'within'
if __name__ == '__main__':
    for W in sys.argv[1:]:
        T = json.load(open(O / f'{W}-hairs.json')); m = np.load(O / f'{W}-mask.npy'); X, Y = AT['scarab' if W == 'cross' else W]; w = __import__('plant').planted(W) if W == 'cross' else bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; V = {n: np.load(O / f'{W}-m-{n}.npy', mmap_mode='r') for n in ('off', 'on', 'ring')}; V['merge'] = np.load('G:/strehl-work/qf-glintshape/cross/today.npy' if W == 'cross' else f'G:/strehl-work/qf-pitdiscs/ref/{W}-today.npy', mmap_mode='r')
        last = -1
        T.sort(key=lambda o: o['plane'])
        for o in T:
            if o['plane'] != last: last = o['plane']; p = np.asarray(w.planes[last])
            v = m[tuple(np.array(o['px']).T)]; i, f = v > .5, v < .05; o['kind'] = kind(o, m); s = part(p, o, i); o['in'] = {n: float(part(x, o, i) / s) for n, x in V.items()}; o['out'] = {n: float(part(x, o, f) / part(p, o, f)) for n, x in V.items()} if f.sum() >= 6 else None; q = np.array(o['px'])[i]; o['at'] = [int(X + np.median(q[:, 1])), int(Y + np.median(q[:, 0]))]; o['n'] = int(i.sum())
        json.dump(T, open(O / f'{W}-told.json', 'w')); print(W, len(T), 'lines')
        for sg in (1, -1):
            for k in ('crosses', 'runs in', 'within'):
                U = [o for o in T if o['kind'] == k and o['sign'] == sg]
                if not U: continue
                a = {n: np.array([o['in'][n] for o in U]) for n in V}; h = a['off'] >= .5; r = a['on'][h] / a['off'][h]; z = [o['out'] for o in U if o['out']]; q = np.array([c['on'] / c['off'] for c in z if c['off'] >= .5])
                print('  %-6s %-8s %4d | held at half: off %3d, on %3d, ring %3d (window\'s merge %3d) | cut: on %d, ring %d; won: on %d, ring %d | of those off holds, on/off: middle %.2f, under .7 %d, under half %d | the same lines outside the mask: middle %.2f, under .7 %d of %d' % ('lit' if sg > 0 else 'dark', k, len(U), h.sum(), (a['on'] >= .5).sum(), (a['ring'] >= .5).sum(), (a['merge'] >= .5).sum(), (h & (a['on'] < .5)).sum(), (h & (a['ring'] < .5)).sum(), (~h & (a['on'] >= .5)).sum(), (~h & (a['ring'] >= .5)).sum(), np.median(r) if len(r) else 0, (r < .7).sum(), (r < .5).sum(), np.median(q) if len(q) else 0, (q < .7).sum(), len(q)))
        U = sorted([o for o in T if o['in']['off'] >= .5 and o['in']['on'] < .7 * o['in']['off']], key=lambda o: o['in']['on'] / o['in']['off']); print('  cut (x,y,plane glint kind n off>on ring):', ' '.join('%d,%d,%d(g%d %s %s %d %.2f>%.2f %.2f)' % (*o['at'], o['plane'], o['glint'], 'b' if o['sign'] > 0 else 'd', o['kind'], o['n'], o['in']['off'], o['in']['on'], o['in']['ring']) for o in U[:40]))
