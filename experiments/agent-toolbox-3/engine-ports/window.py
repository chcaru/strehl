"""The replayed windows as pictures, all through one matrix and one curve.

    python -B window.py <control master.tiff> <out.jpg|png> <exposure EV> <arm>[,<arm>...] [<x,y,w,h> native crop in the window]
The matrix (camera colours to the master's) is a least-squares fit of the replayed control to the render's own master
over the same window; its residual says how near the proof is to the render.
"""
import sys
import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import uniform_filter

WIN = 'G:/strehl-work/tb3-engine-ports/win/'
X, Y, W, H = 2700, 1000, 768, 768
SITES = [(0, 4, 5), (6, 1, 7), (8, 2, 9), (10, 11, 3)]


def rgb(arm):
    if arm == 'even-after':             # programs/even.wgsl's sum, done once to the finished window instead
        o = rgb('none')
        g = 0.5 * (o[0::2, 1::2, 1] + o[1::2, 0::2, 1])
        mean = np.maximum(uniform_filter(g, 41, mode='nearest'), 0)
        return o * (700 / (np.repeat(np.repeat(mean, 2, 0), 2, 1) + 200))[..., None]
    p = np.fromfile(WIN + arm + '.f32', '<f4').reshape(12, H, W)
    o = np.empty((2 * H, 2 * W, 3), 'f4')
    for s, c in enumerate(SITES):
        for j in range(3):
            o[s >> 1::2, s & 1::2, j] = p[c[j]]
    if arm == 'squeeze':                # undo programs/squeeze.wgsl by its own largest channel
        m = np.maximum(o.max(2), 0)
        x = np.linspace(0, 60000, 60001)
        back = np.interp(m, x * (1 + x / 2000) ** -0.6, x)
        o *= np.where(m > 0, back / np.maximum(m, 1e-6), 1)[..., None]
    return o


def matrix(master):
    m = np.asarray(tifffile.memmap(master, mode='r')[2 * Y:2 * (Y + H), 2 * X:2 * (X + W)], 'f8')
    a = rgb('none').astype('f8')
    A, B = a[::3, ::3].reshape(-1, 3), m[::3, ::3].reshape(-1, 3)
    M = np.linalg.lstsq(A, B, rcond=None)[0]
    r = a.reshape(-1, 3) @ M - m.reshape(-1, 3)
    print('replay against the render: rms difference %.2f %% of the rms light, median |difference| %.2f %%'
          % (100 * np.sqrt((r ** 2).mean() / (m ** 2).mean()),
             100 * np.median(np.abs(r).sum(1) / np.maximum(np.abs(m.reshape(-1, 3)).sum(1), 1e-6))))
    return M


def main(master, out, ev, arms, crop=None):
    M = matrix(master)
    row = []
    for arm in arms.split(','):
        z = np.maximum(rgb(arm) @ M, 0) * 2 ** float(ev)
        z = z / (1 + z)
        z = np.where(z < .0031308, 12.92 * z, 1.055 * np.maximum(z, 1e-9) ** (1 / 2.4) - .055)
        im = np.rot90((np.clip(z, 0, 1) * 255).astype('u1'))      # head up
        if crop:
            x, y, w, h = map(int, crop.split(','))
            assert max(w, h) <= 400
            im = im[y:y + h, x:x + w]
        else:
            im = np.asarray(Image.fromarray(im).resize((768, 768), Image.LANCZOS))
        row += [im, np.full((im.shape[0], 10, 3), 70, 'u1')]
    Image.fromarray(np.hstack(row[:-1])).save(out, **({'quality': 94} if out.endswith('jpg') else {}))


if __name__ == "__main__":
    main(*sys.argv[1:])
