"""python shots.py beetle|scarab LIST.json : for each place [x, y] that a kept window holds, the shot with the most drawing shared with the next in 49 px round it (the reviewer's rule), 208 px of it in the master's colours. -> shots-SUBJECT.npz, added to."""
from common import *
S = 104; s = sys.argv[1]; P = [tuple(p[:2]) for p in json.loads(pathlib.Path(sys.argv[2]).read_text())]; f = Z / ('shots-%s.npz' % s); have = dict(np.load(f)) if f.exists() else {}
M = np.load('G:/strehl-work/qf-review-joinblack/r4/matrix-%s.npy' % s).astype('f4'); gb = lambda a, q: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), q, borderType=cv2.BORDER_REPLICATE)
def block(n, fh, q):
    w, h = head(n)['rect'][2:]; N = w * h; fh.seek(q[0]); l = q[1]
    if l > N: return np.frombuffer(fh.read(4 * N), '<f4').reshape(h, w)
    p = np.frombuffer(fh.read(2 * N), '<u2').astype('f4'); at = np.frombuffer(fh.read(4 * l), '<u4'); p[at] = np.frombuffer(fh.read(4 * l), '<f4'); return p.reshape(h, w)
def plane(n, fh, k, colours=(0, 1, 2)):
    w, h = head(n)['rect'][2:]; out = np.empty((2 * h, 2 * w, len(colours)), 'f4')
    for (dx, dy, c), q in zip(head(n)['sites'], head(n)['frames'][k]['blocks']):
        if c in colours: out[dy::2, dx::2, colours.index(c)] = block(n, fh, q)
    return np.rot90(out)
steady = lambda g: 2 / np.sqrt(.404) * np.sqrt(np.maximum(g, 0) + 4.4); fine = lambda c: (gb(steady(c), .8) - gb(steady(c), 2.5))[10:-10, 10:-10]
left = [p for p in dict.fromkeys(P) if '%d,%d' % p not in have]
for n in WIN[s]:
    x0, y0, w, h = frame(n); T = [p for p in left if min(p[0] - x0, p[1] - y0, x0 + w - p[0], y0 + h - p[1]) >= S]; left = [p for p in left if p not in T]
    if not T: continue
    with open(KEPT / n / 'planes.bin', 'rb') as fh:
        N = len(head(n)['frames']); E = np.zeros((N - 1, len(T))); last = None
        for k in range(N):
            g = plane(n, fh, k, (1,))[..., 0]; b = [fine(g[y - y0 - 34:y - y0 + 34, x - x0 - 34:x - x0 + 34]) for x, y in T]
            if last is not None: E[k - 1] = [(u * v).mean() for u, v in zip(b, last)]
            last = b
        best = E.argmax(0)
        for k in sorted(set(best.tolist())):
            v = plane(n, fh, k)
            for (x, y), q in zip(T, best):
                if q == k: have['%d,%d' % (x, y)] = np.ascontiguousarray(v[y - y0 - S:y - y0 + S, x - x0 - S:x - x0 + S]) @ M
    print(n, len(T), 'places', flush=True)
np.savez(f, **have); print('no shot:', left)
