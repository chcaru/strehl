"""The same hairs in another capture of the same animal: does the fine colour repeat?

    python otherday.py MASTER DEPTH.json WARPMAP CAPTURE OTHER x,y,n,plane [...] [sheet=OUT.png]

OTHER is a capture of the same pose (here at f/5.6, 5 s, half a day earlier; CAPTURE is f/8, 10 s). Its four-shot planes
are found by the journal (longest shutter), the place by correlation of green, then shift, scale and turn are fitted on
green; red and blue take one common offset each, fitted on this capture. The null is OTHER's colour shifted by 9 px along
and across the place. Fine colour as in planes.py, both sides with the engine's 1 px colour smoothing.
A lens fault would repeat too, so the last line asks the same of the colour that no 7 x 7 kernel from green can make.
"""
import json
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi, optimize, signal

from crop import code
from detect import count, hair, line, white
from lens import predict
from planes import INV, corr, fine, planes, rms, smooth
from rawplane import A7CR, WB, Stack, decode, sites


def base(folder):
    out = {}
    for ln in open(folder + '/events.jsonl', encoding='utf-8'):
        e = json.loads(ln)
        if e['event'] == 'capture_buffered' and len(e['data']['response']['files']) == 4:
            s = e['data']['exposure']['shutter']
            t, o = (s >> 16) / (s & 65535), e['data']['ordinal']
            if o not in out or t >= out[o][0]:
                out[o] = (t, [f['name'] for f in sorted(e['data']['response']['files'], key=lambda f: f['member_index'])])
    return out


def band(v):
    v = ndi.gaussian_filter(v, 1)
    return v - ndi.gaussian_filter(v, 8)


if __name__ == '__main__':
    o = dict(a.split('=', 1) for a in sys.argv[6:] if '=' in a)
    im, w = tifffile.memmap(sys.argv[1], mode='r'), white(sys.argv[1])
    s = Stack(sys.argv[4], sys.argv[2], sys.argv[3], im)
    g2 = base(sys.argv[5])
    sheet = []
    for a in [a for a in sys.argv[6:] if '=' not in a]:
        x, y, n, p0 = (int(v) for v in a.split(','))
        cam, fit, off = planes(s, x, y, n, [p0, p0 + 1, p0 + 2])
        t = np.nan_to_num(np.asarray(im[y:y + n, x:x + n, :3], np.float32))
        m = hair(t / w)
        m[:12] = m[-12:] = m[:, :12] = m[:, -12:] = False
        ref = cam[1][..., 1]
        best = None
        for q in range(p0 - 4, p0 + 7, 2):
            mem = [decode(sys.argv[5], f) for f in g2[q][1]]
            X, Y = max(x - 160, 8), max(y - 160, 8)
            N = min(n + 320, 9504 - X - 8, 6336 - Y - 8)
            big = sites(mem, Y, X, N) / 14848 * np.array(WB, np.float32)
            b, r = band(big[..., 1]), band(ref)
            c = signal.fftconvolve(b, r[::-1, ::-1], 'valid') / np.sqrt(signal.fftconvolve(b * b, np.ones_like(r), 'valid').clip(1e-12) * (r * r).sum())
            i = np.unravel_index(c.argmax(), c.shape)
            if best is None or c.max() > best[0]:
                best = (float(c.max()), q, i, big)
        score, q, i, big = best
        yy, xx = np.mgrid[0:n, 0:n] - (n - 1) / 2

        def at(c, d):
            k, r = 1 + d[2] * 1e-3, d[3] * 1e-3
            return ndi.map_coordinates(big[..., c], [i[0] + d[1] + (n - 1) / 2 + k * yy + r * xx,
                                                     i[1] + d[0] + (n - 1) / 2 + k * xx - r * yy], order=3, mode='nearest')

        def loss(d, c=1, u=None):
            v, r = band(at(c, d if u is None else (u[0] + d[0], u[1] + d[1], u[2], u[3]))), band(cam[1][..., c])
            return 1 - (v * r)[8:-8, 8:-8].sum() / np.sqrt((v * v)[8:-8, 8:-8].sum() * (r * r)[8:-8, 8:-8].sum())
        u = optimize.minimize(loss, (0, 0, 0, 0), method='Nelder-Mead', options=dict(
            xatol=.005, fatol=1e-7, maxiter=800, initial_simplex=[(0, 0, 0, 0), (.5, 0, 0, 0), (0, .5, 0, 0), (0, 0, 2, 0), (0, 0, 0, 2)]))
        co = [optimize.minimize(loss, (0, 0), args=(c, u.x), method='Nelder-Mead',
                                options=dict(initial_simplex=[(0, 0), (.4, 0), (0, .4)])).x if c != 1 else np.zeros(2) for c in range(3)]
        other = np.stack([at(c, (u.x[0] + co[c][0], u.x[1] + co[c][1], u.x[2], u.x[3])) for c in range(3)], -1)
        gain = [(other[..., c] * cam[1][..., c]).sum() / (other[..., c] ** 2).sum() for c in range(3)]
        A, B = (smooth(v) @ INV / w for v in (cam[1], (other * gain).astype(np.float32)))
        fa, fb = fine(A), fine(B)
        null = [corr(fa, np.roll(fb, d, ax), m) for d in (9, -9) for ax in (0, 1)]
        print('place %s hair px %d: other capture plane %d, moved (%+.1f, %+.1f) px, green agrees %.3f, colour offsets %s' % (
            a, m.sum(), q, i[1] + X - x + u.x[0], i[0] + Y - y + u.x[1], 1 - u.fun, np.round(co, 2).tolist()))
        print('  fine colour rms: this %.2f, other %.2f; correlation %.3f; null (9 px off) %s' % (
            rms(fa, m), rms(fb, m), corr(fa, fb, m), ' '.join('%+.3f' % v for v in null)))
        la, lb = (f - fine(smooth(predict(v)) @ INV / w) for f, v in ((fa, cam[1]), (fb, (other * gain).astype(np.float32))))
        null = [corr(la, np.roll(lb, d, ax), m) for d in (9, -9) for ax in (0, 1)]
        print('  what the lens model (lens.py) leaves in each capture on its own: rms %.2f and %.2f; correlation %.3f; null %s' % (
            rms(la, m), rms(lb, m), corr(la, lb, m), ' '.join('%+.3f' % v for v in null)))
        z = float(np.percentile(t, 99)) / w
        sheet.append(np.concatenate([np.pad(code(v[40:120, 40:120], z).repeat(5, 0).repeat(5, 1), ((0, 4), (0, 4), (0, 0)),
                                            constant_values=128) for v in (t / w, A, B)], 1))
    if 'sheet' in o:
        Image.fromarray(np.concatenate(sheet, 0)).save(o['sheet'])
