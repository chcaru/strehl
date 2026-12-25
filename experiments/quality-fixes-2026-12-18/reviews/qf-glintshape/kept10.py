"""What each picture keeps of real lines (thin.json: 3 to 14 px from a glint; thinon.json: on it), over the line's own plane.  python kept10.py <window> <list> <name>=<file> ..."""
import os, json, sys, numpy as np, cv2, bench, pathlib, thin_k as t; from orient import AT
W = sys.argv[1]; del sys.argv[1]; T = json.load(open(sys.argv[1])); X, Y = AT[W]; w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide
def con(v, o):
    a = np.array(o['px']); y0, x0 = np.maximum(a.min(0) - 12, 0); y1, x1 = a.max(0) + 13; c = np.ascontiguousarray(v[y0:y1, x0:x1, 1]).astype(np.float32); a = a - [y0, x0]; r = o['sign'] * np.stack([cv2.filter2D(c, -1, k) for k in t.K]); k = np.array(o['way']); g = lambda dy, dx: np.median(r[k, np.clip(a[:, 0] + dy, 0, c.shape[0] - 1), np.clip(a[:, 1] + dx, 0, c.shape[1] - 1)]); return max(g(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
S = np.array([con(w.planes[o['plane']], o) for o in T]); sg = np.array([o['sign'] for o in T]); K = {}
for a in sys.argv[2:]: n, f = a.split('='); v = np.load(f, mmap_mode='r'); K[n] = np.array([con(v, o) for o in T]) / S
first = list(K)[0]; held = K[first] >= .5; print(W, pathlib.Path(sys.argv[1]).name, len(T), 'lines (bright %d); %s holds %d' % ((sg > 0).sum(), first, held.sum()))
for n, v in K.items(): r = v[held] / K[first][held]; print('  %-14s held at half or more: %d (bright %d, dark %d) | of those the first holds: under .9 %d, under .7 %d, under half %d | gained %d, lost %d' % (n, (v >= .5).sum(), ((v >= .5) & (sg > 0)).sum(), ((v >= .5) & (sg < 0)).sum(), (r < .9).sum(), (r < .7).sum(), (r < .5).sum(), ((v >= .5) & ~held).sum(), ((v < .5) & held).sum()), flush=True)
for n in [k for k in K if 'form' in k or 'joint' in k][:3]:
    r = np.where(held, K[n] / np.maximum(K[first], .01), 9); print('  ', n, 'worst:', ' '.join('%d,%d,%d(%s %d px %.2f>%.2f)' % (X + a[1], Y + a[0], T[i]['plane'], 'b' if sg[i] > 0 else 'd', len(T[i]['px']), K[first][i], K[n][i]) for i in np.argsort(r)[:10] for a in [np.median(np.array(T[i]['px']), 0).astype(int)]))
