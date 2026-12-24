"""One more master against a measured pair, on one thread, under 2 GB.   python -B one-arm.py <tag> <whole npz of the rule> <whole npz of a known arm> <scan folder> <known master> <new master>

E as in the review's whole.py. The known master must give back its npz, or the figures of the new one are worth nothing."""
import sys

import cv2
import numpy as np
import tifffile

cv2.setNumThreads(1)
tag, n1, n2, scan, *fs = sys.argv[1:]
a, b = np.load(n1), np.load(n2)
H, W, N = 3168, 4752, 16
G = lambda v, q: cv2.GaussianBlur(v, (0, 0), q)  # noqa: E731
band = lambda v: G(v, .7) - G(v, 4)  # noqa: E731
blk = lambda v: v.reshape(H // N, N, W // N, N).transpose(0, 2, 1, 3).reshape(H // N, W // N, -1)  # noqa: E731
rms = lambda v: np.sqrt((blk(v).astype(np.float64) ** 2).mean(-1))  # noqa: E731
r, q = (np.array(np.load('%s/%s' % (scan, n), mmap_mode='r')[1], np.float32) for n in ('refc.npy', 'refc6.npy'))
br = band(r)
sR = np.maximum(rms(br), 1e-9)
firm = a['tex'] & (rms(band(q) - br) / sR < .15) & (np.abs(blk(q).mean(-1) / np.maximum(blk(r).mean(-1), 1e-6) - 1) < .03)
k = firm & (a['e0'] > .5)
kf = k & (sR < .08 * a['mR'])
for f in fs:
    m = tifffile.memmap(f, mode='r')
    L = np.concatenate([np.asarray(m[y:y + 1584, :, :3]).reshape(792, 2, W, 2, 3).mean((1, 3), dtype=np.float32) @ a['A'] for y in range(0, 6336, 1584)])
    e = rms(band(L) - br) / sR
    v = [np.median(x[k]) for x in (a['e0'], a['e1'], e)]
    w = [np.median(x[kf]) for x in (a['e0'], a['e1'], e)] if kf.sum() > 4 else [np.nan] * 3
    print('%s %s: firm, default fails %d | E %.3f, %.3f, %.3f, kept %.0f %% | faint %d: %.3f, %.3f, %.3f | firm blocks worse than the rule by 0.1: %d, failing with this arm alone %d | greatest difference from the known npz %.2g' % (
        tag, f.split('/')[-2], k.sum(), *v, 100 * (v[0] - v[2]) / (v[0] - v[1]), kf.sum(), *w, (e - a['e1'] > .1)[firm].sum(), (firm & (e > .5) & (a['e1'] <= .5) & (a['e0'] <= .5)).sum(), np.abs(e - b['e1'])[a['tex']].max()))
