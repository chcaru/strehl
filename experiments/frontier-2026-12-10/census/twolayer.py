"""Census lane, part 2: where does a pixel hold two sharp layers, and which one does the master show?

  python twolayer.py <stack name> [x=0 y=0 size=0] [sep=6] [frac=0.25] [view=x,y,size,zoom,gain]

Per pixel and plane a focus measure: energy of the luminance band between Gaussians of sigma 0.8 and 2.0 px,
smoothed (sigma 1.5 px), minus that plane's noise floor (the 20th percentile of the measure over the crop).
The focus curve along the planes is smoothed (sigma 1 plane) and its local maxima listed. A pixel is
**two-layered** when it has two maxima at least `sep` planes apart, the weaker at least `frac` of the stronger
and above 6 times the floor. Front = the nearer (higher plane index), back = the farther.

For the two-layered pixels: which plane does the master's detail follow? The band-pass of the master is
correlated (over a 9 px window) with the band-pass of the front plane and of the back plane. Reported: the
share of the crop that is two-layered; of those, the share where the back layer is the stronger one; and the
share where the master follows the back (correlation with back > with front + 0.1), the front, or neither.

Fooled by: specular glints, which focus at a virtual depth (a two-peak curve without an occlusion), counted
here as two-layered; a repeated texture whose band-pass correlates by chance (the 9 px window keeps that low).
Control: the same analysis on a single-depth patch must find almost no two-layered pixels (run on the
`bfly8-tips` hair tips over the ground, whose hairs are one layer over nothing).
"""
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import edge  # noqa: E402
from stackview import show, OUT  # noqa: E402


def band(a):
    return ndi.gaussian_filter(a, 0.8) - ndi.gaussian_filter(a, 2.0)


def analyse(name, sep=6, frac=0.25):
    z, lum, mas = edge.load(name)
    planes = np.array(z['planes'])
    bp = np.stack([band(l) for l in lum])
    E = np.stack([ndi.gaussian_filter(b * b, 1.5) for b in bp])
    floor = np.percentile(E, 20, axis=(1, 2))
    E = np.clip(E - floor[:, None, None], 0, None)
    Es = ndi.gaussian_filter1d(E, 1.0, axis=0)
    n = len(planes)
    ismax = np.zeros_like(Es, bool)
    ismax[1:-1] = (Es[1:-1] >= Es[:-2]) & (Es[1:-1] > Es[2:])
    top = Es.max(axis=0)
    k1 = Es.argmax(axis=0)
    # the best second maximum at least `sep` planes from the first
    idx = np.arange(n)[:, None, None]
    cand = np.where(ismax & (np.abs(idx - k1[None]) >= sep), Es, 0)
    k2 = cand.argmax(axis=0)
    e2 = cand.max(axis=0)
    two = (e2 >= frac * top) & (e2 > 6 * np.median(floor))
    front = np.where(two, np.maximum(k1, k2), k1)
    back = np.where(two, np.minimum(k1, k2), k1)
    return dict(z=z, lum=lum, mas=mas, planes=planes, bp=bp, E=Es, two=two, front=front, back=back, k1=k1, floor=floor)


def follow(a, kv_sep=None):
    bm = band(a['mas'])
    bp = a['bp']
    scale = np.sqrt((bm ** 2).mean() / (bp ** 2).mean())

    def corr(k):
        p = np.take_along_axis(bp, k[None], axis=0)[0] * scale
        num = ndi.uniform_filter(bm * p, 9)
        den = np.sqrt(ndi.uniform_filter(bm * bm, 9) * ndi.uniform_filter(p * p, 9)) + 1e-20
        return num / den

    return corr(a['front']), corr(a['back'])


if __name__ == '__main__':
    pos = [s for s in sys.argv[1:] if '=' not in s]
    kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
    name = pos[0]
    a = analyse(name, int(kv.get('sep', 6)), float(kv.get('frac', 0.25)))
    two, front, back, k1 = a['two'], a['front'], a['back'], a['k1']
    cf, cb = follow(a)
    lit = a['E'].max(axis=0) > 6 * np.median(a['floor'])
    inner = np.zeros_like(two)
    inner[12:-12, 12:-12] = True
    T = two & inner
    print('%s: lit pixels %.3f of the crop; two-layered %.3f of the lit pixels (%d px)' % (name, (lit & inner).mean() / inner.mean(), T.sum() / max(1, (lit & inner).sum()), T.sum()))
    if T.sum():
        gap = (front - back)[T]
        back_stronger = (k1 == back)[T]
        fb = (cb > cf + 0.1)[T]
        ff = (cf > cb + 0.1)[T]
        print('  plane gap between the layers: median %d, 90th pct %d' % (np.median(gap), np.percentile(gap, 90)))
        print('  back layer is the stronger one: %.3f' % back_stronger.mean())
        print('  master follows the back layer %.3f, the front layer %.3f, neither clearly %.3f' % (fb.mean(), ff.mean(), 1 - fb.mean() - ff.mean()))
        print('  where the back is stronger: master follows back %.3f front %.3f' % (fb[back_stronger].mean(), ff[back_stronger].mean()))
        if (~back_stronger).any():
            print('  where the front is stronger: master follows back %.3f front %.3f' % (fb[~back_stronger].mean(), ff[~back_stronger].mean()))
        print('  share of the lit crop where a front layer exists and the master follows the back: %.4f' % ((two & inner & (cb > cf + 0.1)).sum() / max(1, (lit & inner).sum())))
    if 'view' in kv:
        x, y, size, zoom, gain = [float(v) for v in kv['view'].split(',')]
        x, y, size, zoom = int(x), int(y), int(size), int(zoom)
        z = a['z']
        M = z['colour']
        white = float(z['white'])
        sl = (slice(y, y + size), slice(x, x + size))
        rgb = z['rgb']
        pick = lambda k: (np.take_along_axis(rgb, k[None, :, :, None], axis=0)[0] @ M.T)[sl] / white * gain
        mark = np.zeros((size, size, 3))
        mark[..., 0] = (two & (cb > cf + 0.1))[sl]
        mark[..., 1] = (two & (cf > cb + 0.1))[sl]
        mark[..., 2] = (two & ~(cb > cf + 0.1) & ~(cf > cb + 0.1))[sl]
        panels = [z['master'][sl] / white * gain, pick(k1), pick(front), pick(back), mark * 0.8]
        f = OUT / ('%s-twolayer-master-strongest-front-back-map-x%d-y%d-s%d-x%dview-gain%g.png' % (name, x, y, size, zoom, gain))
        Image.fromarray(show(panels, zoom)).save(f)
        print(f)
