"""Review of qf-closeupp0: how far red and blue sit from green, by tile. python -I fringe.py label=<master> ...
Control: green against itself moved by (0.6, -0.4) must read that."""
import sys
import cv2, numpy as np, tifffile
from skimage.registration import phase_cross_correlation as pc
T = 256; w = np.hanning(T)[:, None] * np.hanning(T)[None]
def nz(a): v = np.log(np.maximum(a, 0) + .3 * a.mean()); return (v - v.mean()) * w
for s in sys.argv[1:]:
    n, p = s.split('=', 1); a = tifffile.imread(p); R = []
    for y in range(T, 6336 - 2 * T, T):
        for x in range(T, 9504 - 2 * T, T):
            t = np.ascontiguousarray(a[y:y + T, x:x + T]); g = t[..., 1]
            if g.mean() < .004 * (1 if 'n' not in n[:1] else 6): continue
            e = np.abs(np.fft.rfft2(nz(g))) ** 2
            if e[20:60, 20:60].mean() < 40: continue
            q = [pc(nz(g), nz(t[..., c]), upsample_factor=20)[0] for c in (0, 2)]
            R.append((x + 128 - 4752, y + 128 - 3168, *q[0][::-1], *q[1][::-1]))
    R = np.array(R)
    for c, k in ((2, 'red'), (4, 'blue')):
        d = R[:, c:c + 2]; ok = np.hypot(*d.T) < 6; D = np.c_[R[ok][:, :2] / 1000, np.ones(ok.sum())]; f = np.linalg.lstsq(D, d[ok], rcond=None)[0]
        print('%-22s %-4s against green: %d tiles, size median %.2f px, 90 %% %.2f; fitted: shift (%+.2f, %+.2f), growth %+.2f and %+.2f px per 1000 px from the centre' % (n, k, ok.sum(), np.median(np.hypot(*d[ok].T)), np.percentile(np.hypot(*d[ok].T), 90), *f[2], f[0, 0], f[1, 1]))
g = np.random.default_rng(1).random((T, T)); g = cv2.GaussianBlur(g, (0, 0), 1.5); m = cv2.warpAffine(g, np.float64([[1, 0, .6], [0, 1, -.4]]), (T, T), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
print('control, moved by (0.6, -0.4): reads', -pc(nz(g), nz(m), upsample_factor=20)[0][::-1])
