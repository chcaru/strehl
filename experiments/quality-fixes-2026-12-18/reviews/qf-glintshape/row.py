"""Rows of native crops, 4 x, one tone a row. python row.py <window> <out.png> <half> x,y[,plane] ... -- <name>=<file> ...   first column the sharp plane if a plane is given"""
import sys, pathlib, numpy as np, cv2, bench; from orient import AT
W, out, h = sys.argv[1], sys.argv[2], int(sys.argv[3]); i = sys.argv.index('--'); P = [tuple(map(int, a.split(','))) for a in sys.argv[4:i]]; V = [(n, np.load(f, mmap_mode='r')) for n, f in (a.split('=') for a in sys.argv[i + 1:])]; X, Y = AT[W]; Z = max(1, 256 // (2 * h)); w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide
def tone(c, r): k = .35 / max(np.median(r[..., 1]), 5); m = np.median(r.reshape(-1, 3), 0); wb = m.mean() / np.maximum(m, 1); x = np.maximum(c * (.5 + .5 * wb), 0) * k; return 255 * np.minimum(x / (1 + x) * 1.35, 1) ** (1 / 1.8)
R = []
for p in P:
    x, y = p[:2]; s = np.s_[max(y - Y - h, 0):y - Y + h, max(x - X - h, 0):x - X + h]; C = [np.asarray(v[s]).astype(float) for _, v in V]; ref = C[0]; N = [n for n, _ in V]
    if len(p) > 2: C.insert(0, np.asarray(w.planes[p[2]][s]).astype(float)); N.insert(0, 'plane %d' % p[2])
    ims = []
    for n, c in zip(N, C): a = tone(c, ref).repeat(Z, 0).repeat(Z, 1).astype(np.uint8); a = np.pad(a, ((18, 2), (0, 4), (0, 0))); cv2.putText(a, '%s %d,%d' % (n, x, y), (2, 13), 0, .42, (255, 255, 255), 1); ims.append(a)
    R.append(np.hstack(ims))
cv2.imwrite(out, np.vstack(R)[..., ::-1])
