"""Review of lane restore-gear, beetle pass: the masters' fine detail, stack against stack, on the same tiles.

  python master_rings.py <tag n1> <tag n2> <tag n3> <tag n4>

Green of each linear master, 512 px tiles on a grid; per tile the ring power 0.05-0.15 / 0.15-0.25 / 0.25-0.35
cycles/px over the tile's mean squared (exposure-free; the captures differ by a few pixels of drift, which a
512 px power spectrum ignores). Tiles kept: the subject's (mean over 0.08 of the 99th percentile in n1) and
textured (top half of n1's ring-2 power). Amplitude ratios, median and quartiles.
"""
import sys

import numpy as np
import tifffile

sys.path.insert(0, __import__('pathlib').Path(__file__).resolve().parent.as_posix())
from measure import OUT  # noqa: E402

T = 512
f = np.fft.fftfreq(T)
FR = np.hypot(f[:, None], f[None, :])
H = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
RINGS = [(FR >= lo) & (FR < hi) for lo, hi in ((0.05, 0.15), (0.15, 0.25), (0.25, 0.35))]


def rings(tag):
    m = tifffile.memmap(str(OUT / tag / 'master.tiff'))
    h, w = m.shape[:2]
    out, lv = [], []
    for y in range(T, h - 2 * T, T):
        for x in range(T, w - 2 * T, T):
            t = np.asarray(m[y:y + T, x:x + T, 1], np.float32)
            mu = float(t.mean())
            p = np.abs(np.fft.fft2((t - mu) * H)) ** 2
            out.append([float(p[k].sum()) / max(mu, 1e-9) ** 2 for k in RINGS])
            lv.append(mu)
    return np.array(out), np.array(lv)


def main(tags):
    R, L = {}, {}
    for n, t in zip(('n1', 'n2', 'n3', 'n4'), tags):
        R[n], L[n] = rings(t)
    subj = L['n1'] > 0.08 * np.percentile(L['n1'], 99)
    tex = subj & (R['n1'][:, 1] >= np.median(R['n1'][subj, 1]))
    print('tiles: subject %d, textured %d' % (subj.sum(), tex.sum()))
    for a, b in (('n2', 'n4'), ('n2', 'n1'), ('n4', 'n3'), ('n1', 'n3'), ('n4', 'n1')):
        r = np.sqrt(R[a][tex] / R[b][tex])
        print('  %s / %s: %s' % (a, b, '  '.join(
            '%.3f [%.3f, %.3f]' % (np.median(r[:, k]), *np.percentile(r[:, k], [25, 75])) for k in range(3))))


if __name__ == '__main__':
    main(sys.argv[1:])
