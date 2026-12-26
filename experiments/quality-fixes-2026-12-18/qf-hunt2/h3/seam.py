"""L of measure.md over a whole picture, read strip by strip.   python seam.py <name> [...]

Linear pictures are taken through a square root (255 at white) that lets negative light through, so that the ground counts too."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402
import tifffile                                                                                                                 # noqa: E402

import scan                                                                                                                     # noqa: E402
import steps as S                                                                                                               # noqa: E402


def lifted(a):
    a = np.asarray(a, 'f4')
    return np.sign(a) * np.sqrt(np.abs(a)) * 255


def crop_of(name):
    kind, s = name.split('-', 1)
    if kind == 'linear':
        return (lambda x, y, w, h: lifted(mat.linear(s, x, y, w, h))), (0, 0), (6336, 9504)
    if kind == 'out':
        a = tifffile.memmap(mat.G / 'qf-glintring/out' / s / 'master.tiff', mode='r')
        return (lambda x, y, w, h: lifted(np.rot90(np.array(a[x:x + w, a.shape[1] - y - h:a.shape[1] - y]), 1))), (0, 0), (6336, 9504)
    return scan.source(name)


for name in sys.argv[1:]:
    mat.guard()
    crop, (X, Y), (W, H) = crop_of(name)
    for d, (n, across) in enumerate(((H, W), (W, H))):
        z = np.zeros((n // 64, across), 'f4')
        for i in range(0, n // 64 * 64, 512):
            m = min(512, n // 64 * 64 - i)
            for j in range(0, across, 1024):
                a, b = max(j - 4, 0), min(j + 1028, across)
                p = crop(a, i, b - a, m) if d == 0 else crop(i, a, m, b - a)
                z[i // 64:i // 64 + m // 64, j:min(j + 1024, across)] = S.seams(p)[d][:, j - a:min(j + 1024, across) - a]
        out = []
        for g in np.flatnonzero((np.abs(z) > 4).sum(0) >= 4):
            run = 0
            best = (0, 0)
            for k in range(len(z) + 1):
                if k < len(z) and abs(z[k, g]) > 4 and (run == 0 or z[k, g] * z[k - 1, g] > 0):
                    run += 1
                    continue
                best = max(best, (run, k - run))
                run = int(k < len(z) and abs(z[k, g]) > 4)
            if best[0] >= 4:
                out.append((g, best))
        o = X if d == 0 else Y
        w = Y if d == 0 else X
        print('%-18s %-7s seams %3d (master position: pieces of 64 px, from)' % (name, ('upright', 'level')[d], len(out)),
              ['%d:%d@%d' % (g + o, b[0], b[1] * 64 + w) for g, b in sorted(out, key=lambda q: -q[1][0])][:16], flush=True)
        q = np.abs(z).mean(0)
        for m in (64, 128, 256):
            t = np.array([q[(np.arange(across) + o) % m == i].mean() for i in range(m)])
            u = (t - np.median(t)) / (1.4826 * np.median(np.abs(t - np.median(t))))
            print('      mean |z| by position modulo %d: worst' % m, [(int(i), round(float(t[i] / np.median(t)), 3), round(float(u[i]), 1)) for i in np.argsort(-u)[:3]])
