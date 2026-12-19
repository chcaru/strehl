"""Review qf-restack: the dragonfly's brightest glint three ways, native scale, one display transform.

    python -I glint3.py <pub.npy> <fresh.npy> <pub master.tiff> <out.png> <x> <y> <s> <z> <T>

Panels: the published file; the fresh file; the fresh file with every place where the base exposure clipped
drawn white. The clipped places are read from the published render's linear master, which is the base exposure
alone with no highlight fusion (its log: "0 planes fused, 151 the base exposure alone"): a pixel whose largest
green sits on that master's ceiling plateau (at least 0.99 of the box's highest green; red and green share
the plateau value there, 1.0689, blue does not) is clipped there. The
two renders' framings differ by a sub-pixel to two-pixel shift; the shift of the fresh file against the
published one is measured on the box by phase correlation and the mask is moved by it (rounded). "White" is a
neutral at the fresh pixel's largest PQ code, so it is as bright as the fresh pixel's brightest channel.
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'qf-restack' / 'scripts'))
from rv import M2020_TO_709, pq_to_rel, show709  # noqa: E402

W = np.array([0.2627, 0.6780, 0.0593], np.float32)


def shift(a, b):
    fa, fb = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    r = fb * np.conj(fa)
    c = np.fft.ifft2(r / (np.abs(r) + 1e-9)).real
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    n, m = c.shape
    return (ix - m if ix > m // 2 else ix), (iy - n if iy > n // 2 else iy)


def main():
    pub, new, pm, out = sys.argv[1:5]
    x, y, s, z = (int(v) for v in sys.argv[5:9])
    t = sys.argv[9]
    m = 64
    P = np.load(pub, mmap_mode='r')
    N = np.load(new, mmap_mode='r')
    big_p = np.asarray(P[y - m:y + s + m, x - m:x + s + m]).astype(np.float32) @ W
    big_n = np.asarray(N[y - m:y + s + m, x - m:x + s + m]).astype(np.float32) @ W
    dx, dy = shift(big_p, big_n)
    master = np.asarray(tifffile.memmap(pm, mode='r')[y - dy:y - dy + s, x - dx:x - dx + s]).astype(np.float32)
    top = master[..., 1]
    clipped = top >= 0.99 * top.max()
    p = np.asarray(P[y:y + s, x:x + s]).astype(np.float32)
    f = np.asarray(N[y:y + s, x:x + s]).astype(np.float32)
    w = f.copy()
    peak = f.max(-1)
    w[clipped] = peak[clipped][:, None]
    panels = []
    for arr in (p, f, w):
        d = show709(pq_to_rel(arr) @ M2020_TO_709.T, t).repeat(z, 0).repeat(z, 1)
        panels += [d, np.full((d.shape[0], 6, 3), 255, np.uint8)]
    Image.fromarray(np.concatenate(panels[:-1], 1)).save(out)
    print(out, 'shift of the fresh file against the published', dx, dy, 'clipped pixels', int(clipped.sum()),
          'of', s * s, 'ceiling %.4f' % top.max())


if __name__ == '__main__':
    main()
