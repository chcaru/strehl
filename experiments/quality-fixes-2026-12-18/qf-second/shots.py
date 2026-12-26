"""One pass over the planes of a capture's windows: for each cell of 40 px (the grid of the whole picture) what each shot shares with the next.   python -B shots.py harsh|crossed
Also the spread of that band for white noise, and the matrix from camera colours to the master's (a plain fit of the windows' own merge to the chosen master, smooth px)."""
from lib import *
def cells(a, x0, y0):
    i0, j0 = -(-y0 // 40), -(-x0 // 40); a = a[i0 * 40 - y0:, j0 * 40 - x0:]; n, m = a.shape[0] // 40, a.shape[1] // 40; return a[:n * 40, :m * 40].reshape(n, 40, m, 40).swapaxes(1, 2).reshape(n, m, -1), i0, j0
if __name__ == '__main__':
    c = sys.argv[1]; r = np.random.default_rng(3).standard_normal((512, 512)).astype('f4'); left = float(band(r)[40:-40, 40:-40].std()); A, B = [], []
    for q, (x0, y0, w) in enumerate(windows(c)):
        N = len(w.numbers); E = last = None
        for k in range(N):
            g = w.planes[k][..., 1]; b, i0, j0 = cells(band(steady(g)), x0, y0)
            if E is None: E = np.zeros((N - 1, *b.shape[:2]), 'f4'); O = E.copy(); LI = np.zeros((N, *b.shape[:2]), 'f4')
            LI[k] = np.median(cells(g, x0, y0)[0], -1)
            if last is not None: E[k - 1] = (b * last).mean(-1); O[k - 1] = E[k - 1] / np.sqrt((b * b).mean(-1) * (last * last).mean(-1) + 1e-9)
            last = b
        np.savez(OUT / f'shots-{c}-{q}.npz', E=E, O=O, LI=LI, i0=i0, j0=j0, numbers=w.numbers, left=left)
        v = gb(np.ascontiguousarray(w.whole), 6)[8::16, 8::16].reshape(-1, 3); u = gb(part(c, 'unset', y0, y0 + w.shape[0], x0, x0 + w.shape[1]), 6)[8::16, 8::16].reshape(-1, 3); ok = (v.min(-1) > 5) & (v.max(-1) < 4000); A.append(v[ok]); B.append(u[ok])
        print(c, q, N, 'planes,', E.shape[1:], 'cells', flush=True)
    A, B = np.concatenate(A), np.concatenate(B); s = 1 / np.maximum(A.mean(-1, keepdims=True), 5); M = np.linalg.lstsq(A * s, B * s, rcond=None)[0].astype('f4'); np.save(OUT / f'matrix-{c}.npy', M); d = np.abs(A @ M - B) / np.maximum(B.mean(-1, keepdims=True), 5); print('matrix', M.round(3).tolist(), 'left over, middle and 95 %%: %.4f %.4f' % (np.median(d), np.percentile(d, 95)))
