"""Is the hairs' fine colour in single planes, decoded without the engine?

    python planes.py MASTER.tiff DEPTH.json WARPMAP CAPTURE x,y,n,plane [...] [sheet=OUT.png]

Per place: planes p, p+1, p+2 (each its own four shots), on the master's grid (rawplane.py). `fine colour` is OKLab a and
b x 100 less their 5 x 5 mean, rms over the place's hair pixels. Printed: each plane's rms, the correlation of its fine
colour with the next plane's and with the master's, the rms and correlation the injected noise model alone would give
(planted on the planes' mean), and the two greens of a group (two shots, the same scene point): rms of their difference
over what the model allows.
"""
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

from crop import code
from detect import count, detect, hair, lab, line, white
from rawplane import A7CR, WB, Stack

INV = np.linalg.inv(A7CR).T.astype(np.float32)


def smooth(cam):
    v = cam.copy()
    for c in (0, 2):
        v[..., c] = v[..., 1] + ndi.gaussian_filter(v[..., c] - v[..., 1], 1.0)
    return v


def fine(rgb):
    q = lab(rgb)
    return q - np.stack([ndi.uniform_filter(q[..., c], 5) for c in (0, 1)], -1)


def corr(a, b, m):
    return float((a[m] * b[m]).sum() / np.sqrt((a[m] ** 2).sum() * (b[m] ** 2).sum()))


def rms(a, m):
    return float(np.sqrt((a[m] ** 2).sum(-1).mean()))


def planes(s, x, y, n, ps):
    """Camera colour of each plane on the master's grid: its own green placement, one common offset per colour."""
    fit = [s.place(p, x, y, n)[1] for p in ps]
    off = [np.mean([np.subtract(f[c], f[1]) for f in fit], 0) for c in range(3)]
    return [s.place(p, x, y, n, shifts=[tuple(np.add(f[1], off[c])) for c in range(3)])[0] for p, f in zip(ps, fit)], fit, off


if __name__ == '__main__':
    o = dict(a.split('=', 1) for a in sys.argv[5:] if '=' in a)
    path = sys.argv[1]
    im, w = tifffile.memmap(path, mode='r'), white(path)
    s = Stack(sys.argv[4], sys.argv[2], sys.argv[3], im)
    sheet, rng = [], np.random.default_rng(0)
    for a in [a for a in sys.argv[5:] if '=' not in a]:
        x, y, n, p0 = (int(v) for v in a.split(','))
        ps = [p0, p0 + 1, p0 + 2]
        cam, fit, off = planes(s, x, y, n, ps)
        t = np.nan_to_num(np.asarray(im[y:y + n, x:x + n, :3], np.float32))
        tc = t @ A7CR.T.astype(np.float32)
        g = np.array([np.mean([(v[..., c] * tc[..., c]).sum() / (v[..., c] ** 2).sum() for v in cam]) for c in range(3)], np.float32)
        m = hair(t / w)
        print('place', a, 'hair px', int(m.sum()), 'colour offsets', np.round(off, 2).tolist())
        for kind, f in (('as measured', lambda v: v), ('with the engine\'s 1 px colour smoothing', smooth)):
            r = [f(v * g) @ INV / w for v in cam]
            q = [fine(v) for v in r]
            mean = np.mean(cam, 0)
            dn = np.maximum(mean, 0) * 14848 / np.array(WB)
            sim = [fine(f((mean + rng.normal(size=mean.shape) * np.sqrt((.4040 * dn + 1.334 ** 2) / np.array([1, 2, 1]))
                           / 14848 * np.array(WB)).astype(np.float32) * g) @ INV / w) for _ in range(2)]
            z = (sim[0] - sim[1]) / np.sqrt(2)
            print('  %-40s rms %s; plane to next %.3f %.3f, p to p+2 %.3f; to the master %s; noise alone rms %.2f, '
                  'it would allow %.3f' % (kind, ' '.join('%.2f' % rms(v, m) for v in q), corr(q[0], q[1], m), corr(q[1], q[2], m),
                                           corr(q[0], q[2], m), ' '.join('%.3f' % corr(v, fine(t / w), m) for v in q), rms(z, m),
                                           corr(sim[0], sim[1], m)))
            for p, v in zip(ps, r):
                print('   ', line('plane %d' % p, count(v, m)))
            if kind == 'as measured':
                show = r
        print('  master: rms %.2f' % rms(fine(t / w), m))
        print('   ', line('master', count(t / w, m)))
        for p in ps:
            v = s.place(p, x, y, n, 'pair', [tuple(fit[ps.index(p)][1])] * 3)[0]
            d = (v[..., 0] - v[..., 2]) * 14848
            lv = np.maximum(v[..., 0] + v[..., 2], 0) / 2 * 14848
            print('  greens of plane %d from two shots: rms difference %.1f DN, the model\'s %.1f; relative to green %.3f' % (
                p, np.sqrt((d[m] ** 2).mean()), np.sqrt((2 * (.4040 * lv + 1.334 ** 2) * .62)[m].mean()), np.sqrt((d[m] ** 2).mean()) / lv[m].mean()))
        z = float(np.percentile(t, 99))
        sheet.append(np.concatenate([np.pad(code(v, z / k)[:80, :80].repeat(5, 0).repeat(5, 1), ((0, 4), (0, 4), (0, 0)),
                                            constant_values=128) for v, k in [(t, 1)] + [(v, w) for v in show]], 1))
    if 'sheet' in o:
        Image.fromarray(np.concatenate(sheet, 0)).save(o['sheet'])
