"""Review of qf-closeupp0: what a four-shot stack's restoration (with the glint layer) adds in contrast to drawn detail.
python -I restored.py <restored master> <plain master of the same planes> : r1 against e8x4, the same 32 planes, same map."""
import sys
import numpy as np, tifffile
r, p = (np.ascontiguousarray(tifffile.imread(q)[..., 1]) for q in sys.argv[1:3]); T = 256; w = np.hanning(T)[:, None] * np.hanning(T)[None]
f = np.hypot(np.fft.fftfreq(T)[:, None], np.fft.rfftfreq(T)[None]); E = np.arange(0, .4501, .025); ix = np.digitize(f, E) - 1; hi = np.percentile(p, 99.99); X = []
for y in range(T, 6336 - 2 * T, T // 2):
    for x in range(T, 9504 - 2 * T, T // 2):
        a, b = p[y:y + T, x:x + T], r[y:y + T, x:x + T]
        if a.mean() < .01 or a.max() > .9 * hi: continue
        A, B = (np.fft.rfft2((t / a.mean() - t.mean() / a.mean()) * w) for t in (a, b)); q = [((A * A.conj()).real[ix == i].sum(), (A * B.conj()).real[ix == i].sum(), (B * B.conj()).real[ix == i].sum()) for i in range(len(E) - 1)]
        X.append(q)
X = np.array(X); k = X[:, 8:12, 0].sum(1) / X[:, 0:2, 0].sum(1); X = X[k > np.percentile(k, 75)]; s = X.sum(0)
print('sharpest quarter of the tiles: %d' % len(X)); print('cycles/px        ' + ' '.join('%6.3f' % v for v in (E[:-1] + E[1:]) / 2))
print('restored/plain   ' + ' '.join('%6.2f' % v for v in s[:, 1] / s[:, 0])); print('coherence        ' + ' '.join('%6.2f' % v for v in s[:, 1] / np.sqrt(s[:, 0] * s[:, 2])))
