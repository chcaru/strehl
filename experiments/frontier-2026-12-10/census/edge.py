"""Census lane, part 2: profiles across a straight occluding edge in a registered crop stack.

  python edge.py <name> [fg=25] [bg=11] [save=1]

Finds the edge direction on the foreground-focused plane `fg` (the angle whose along-edge average has the
steepest profile), then for the master and every plane prints the across-edge profile of linear luminance
(master units through the stack's colour fit; mean over the edge's length, 1 px bins of signed distance d,
d > 0 on the foreground side). Saves <name>-profiles.npz (d, planes, prof (n, nd), master, theta, origin).
"""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

SCR = pathlib.Path('C:/strehl-scratch/frontier/census')
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def load(name):
    z = np.load(SCR / 'stacks' / (name + '.npz'))
    M = z['colour']
    lum = np.einsum('kyxc,c->kyx', z['rgb'], (LUMA @ M).astype(np.float32))
    return z, lum, z['master'] @ LUMA


def profile(img, theta, half=260, margin=40):
    """Mean of img over lines parallel to the edge; returns (d, mean, count). The normal is (cos, sin) theta."""
    h, w = img.shape[-2:]
    yy, xx = np.mgrid[0:h, 0:w]
    d = (xx - (w - 1) / 2) * np.cos(theta) + (yy - (h - 1) / 2) * np.sin(theta)
    t = -(xx - (w - 1) / 2) * np.sin(theta) + (yy - (h - 1) / 2) * np.cos(theta)
    keep = (np.abs(t) < (min(h, w) / 2 - margin) * 0.7) & (np.abs(d) < half)
    b = np.rint(d[keep]).astype(int) + half
    n = np.bincount(b, minlength=2 * half + 1).astype(float)
    if img.ndim == 2:
        return np.arange(-half, half + 1), np.bincount(b, weights=img[keep], minlength=2 * half + 1) / np.maximum(n, 1), n
    out = np.stack([np.bincount(b, weights=im[keep], minlength=2 * half + 1) / np.maximum(n, 1) for im in img])
    return np.arange(-half, half + 1), out, n


if __name__ == '__main__':
    pos = [s for s in sys.argv[1:] if '=' not in s]
    kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
    name = pos[0]
    z, lum, mas = load(name)
    planes = z['planes'].tolist()
    fg, bg = int(kv.get('fg', 25)), int(kv.get('bg', 11))
    f = lum[planes.index(fg)]
    best = None
    for th in np.deg2rad(np.arange(-60, 60.01, 0.25)):
        d, p, n = profile(f, th)
        s = np.abs(np.diff(ndi.gaussian_filter1d(p, 1.0))).max()
        if best is None or s > best[0]:
            best = (s, th)
    theta = best[1]
    d, pf, n = profile(f, theta)
    g = np.diff(ndi.gaussian_filter1d(pf, 1.0))
    print('edge normal angle %.2f deg; steepest step of the fg plane at d = %d (step %.4g per px)' % (np.rad2deg(theta), d[np.argmax(np.abs(g))], g[np.argmax(np.abs(g))]))
    d, prof, n = profile(lum, theta)
    _, pm, _ = profile(mas, theta)
    np.savez(SCR / 'stacks' / (name + '-profiles.npz'), d=d, planes=np.array(planes), prof=prof, master=pm, theta=theta)
    white = float(z['white'])
    print('profiles in units of the tone white (%.4f); columns: d, master, planes %s' % (white, [bg - 4, bg, bg + 4, (bg + fg) // 2, fg - 3, fg, fg + 3]))
    cols = [planes.index(p) for p in (bg - 4, bg, bg + 4, (bg + fg) // 2, fg - 3, fg, fg + 3) if p in planes]
    for i in range(0, len(d), 10):
        print('%5d  %7.4f  ' % (d[i], pm[i] / white) + '  '.join('%7.4f' % (prof[c, i] / white) for c in cols))
