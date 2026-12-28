import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# eyes.py: chosen | re-made | (the sharp shot, in the kept window, by one matrix and one tone) at 3:1, one display; named, my choice (the most changed cells, apart), and by lot.
import numpy as np, cv2, tifffile
G = 'G:/strehl-work/'; O = G + 'tb-review-finish2/'
A = [tifffile.memmap(p, mode='r') if False else tifffile.TiffFile(p).asarray(out='memmap') for p in (G + 'finals-2026-12-26/sternocera-b-deep.tiff', O + 'out/new/b.tif')]
H, W = A[0].shape[:2]; c = 48
mean = lambda f: np.concatenate([f(y).reshape(c, W // c, c, -1).mean((0, 2))[None] for y in range(0, H // c * c, c)])
d = mean(lambda y: np.abs(A[0][y:y+c].astype(np.float32) - A[1][y:y+c]).max(-1)[..., None])[..., 0] / 257
lit = mean(lambda y: A[0][y:y+c].max(-1).astype(np.float32)[..., None])[..., 0] / 257
np.save(O + 'cells.npy', np.stack([d, lit]))
at = lambda i: (int(i % d.shape[1]) * c + c // 2, int(i // d.shape[1]) * c + c // 2)
big = [];  bg = d.copy()
for _ in range(10):
    i = int(bg.argmax()); big.append(at(i)); y, x = divmod(i, d.shape[1]); bg[max(y-5,0):y+6, max(x-5,0):x+6] = 0
lot = [at(i) for i in np.random.default_rng(27122).choice(np.flatnonzero(lit > 6), 10, replace=False)]
named = [(4934,3574), (2875,3750), (4187,1337), (1725,4650), (5272,3960), (2592,4091)]
z = np.load(O + 'shots.npz'); x0, y0 = int(z['x0']), int(z['y0']); R = z['rgb']; r = 72; K = 3
prof = lambda a: np.clip(a, 0, 1)
def tone(x, y):                   # the shot through the picture's own tone: a curve and a matrix fitted here, by the new and the old picture's mean over the 300 px round it
    s = R[max(y-150-y0,0):y+150-y0, max(x-150-x0,0):x+150-x0]; h, w = s.shape[:2]; X, Y = max(x-150, x0), max(y-150, y0)
    t = (A[0][Y:Y+h, X:X+w].astype(np.float32) + A[1][Y:Y+h, X:X+w]) / 131070
    b = lambda a: cv2.GaussianBlur(a, (0, 0), 4)[::3, ::3].reshape(-1, 3); q = lambda v: np.concatenate([np.sqrt(np.maximum(v, 0)), np.maximum(v, 0)**.25, np.ones_like(v[..., :1])], -1)
    m = np.linalg.lstsq(q(b(s)), b(t), rcond=None)[0]; return lambda v: np.clip(q(v) @ m, 0, 1)
def tile(a, x, y): return cv2.resize(a, (2*r*K, 2*r*K), interpolation=cv2.INTER_NEAREST)
for name, P in (('named', named), ('big', big), ('lot', lot)):
    rows = []
    for x, y in P:
        X, Y = min(max(x, r), W - r), min(max(y, r), H - r)
        cut = [np.ascontiguousarray(a[Y-r:Y+r, X-r:X+r] >> 8).astype(np.uint8) for a in A]
        ok = R.shape[1] > X - x0 + r and X - x0 >= r and Y - y0 >= r and R.shape[0] > Y - y0 + r
        cut.append((tone(X, Y)(R[Y-y0-r:Y-y0+r, X-x0-r:X-x0+r]) * 255).astype(np.uint8) if ok else np.zeros_like(cut[0]))
        t = np.concatenate([tile(v, x, y) for v in cut], 1); cv2.putText(t, f'{x},{y}', (6, 20), 0, .6, (255, 255, 90), 1, cv2.LINE_AA); rows.append(t)
    for n in range(0, len(rows), 4): cv2.imwrite(f'{O}eyes-{name}-{n//4}.png', np.concatenate(rows[n:n+4])[..., ::-1])
    print(name, [(p, round(float(d[p[1]//c, p[0]//c]), 1)) for p in P], flush=True)
