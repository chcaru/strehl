"""Question 4 and 5a in the finished picture.

    python -B finish.py blind <off avif> <on avif> <pict json> <out folder> <seed>
        Twelve pairs, 400 px native, sides in random order, the key in key.json (not to be opened before the answers are written):
        eight at the sites whose line stands out most in the unset linear master, four at weak sites that do not stand out at all.
    python -B finish.py pair <off avif> <on avif> <x,y>=<gain>=<out png> [...]      x,y in this file's pixels
    python -B finish.py ground <off avif> <on avif> [more avif]               black ground, held-down body, places that moved"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

M709 = np.array([[1.6605, -.5876, -.0728], [-.1246, 1.1329, -.0083], [-.0182, -.1006, 1.1187]], np.float32)


def load(path):
    """Nits, Rec.2020 (PQ, 10 bit)."""
    p = (np.arange(1024) / 1023) ** (32 / 2523)
    lut = (1e4 * (np.maximum(p - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * p)) ** (16384 / 2610)).astype(np.float32)
    return lut[imagecodecs.avif_decode(pathlib.Path(path).read_bytes())[..., :3]]


def show(a, gain=1.0):
    v = np.clip(a * gain / 203 @ M709.T, 0, 1)
    v = np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055)
    return Image.fromarray((v * 255 + .5).astype(np.uint8))


def crop(a, x, y, n=400):
    x0, y0 = int(min(max(x - n / 2, 0), a.shape[1] - n)), int(min(max(y - n / 2, 0), a.shape[0] - n))
    return a[y0:y0 + n, x0:x0 + n], x0, y0


def pair(l, r, x, y, gain, out, names):
    c, x0, y0 = crop(l, x, y)
    im = Image.new('RGB', (806, 416))
    for i, (a, t) in enumerate(((l, names[0]), (r, names[1]))):
        im.paste(show(crop(a, x, y)[0], gain), (406 * i, 16))
        ImageDraw.Draw(im).text((406 * i + 3, 2), '%s  origin %d,%d%s' % (t, x0, y0, '' if gain == 1 else '  light x%g' % gain), fill=(255, 255, 255))
    im.save(out)
    return x0, y0


if __name__ == '__main__':
    what, A, B = sys.argv[1], load(sys.argv[2]), load(sys.argv[3])
    if what == 'pair':
        for q in sys.argv[4:]:
            at, gain, out = q.split('=')
            x, y = map(float, at.split(','))
            print(pair(A, B, x, y, float(gain), out, ('switch off', 'switch on')), out)
    if what == 'blind':
        d = json.load(open(sys.argv[4]))
        out = pathlib.Path(sys.argv[5])
        out.mkdir(parents=True, exist_ok=True)
        rng = np.random.default_rng(int(sys.argv[6]))
        s = [q for q in d['sites'] if 'mx' in q]
        top = sorted((q for q in s if q['dn'] >= 20), key=lambda q: -q['off_z'])[:8]
        weak = [q for q in s if q['dn'] < 20 and abs(q['off_z']) < 1]
        k = A.shape[1] / 9504
        use = top + [weak[i] for i in rng.choice(len(weak), 4, replace=False)]
        key = []
        for i, j in enumerate(rng.permutation(len(use))):
            q, flip = use[j], bool(rng.integers(2))
            g = 8.0 if q['back'] < 4 else 1.0
            pair(*((B, A) if flip else (A, B)), q['mx'] * k, q['my'] * k, g, out / ('blind-%02d.png' % i), ('left', 'right'))
            key.append(dict(i=i, on='left' if flip else 'right', site=[q['x'], q['y']], dn=q['dn'], z=q['off_z'], at=[q['mx'], q['my']]))
        json.dump(key, open(out / 'key.json', 'w'), indent=0)
    if what == 'ground':
        arms = {'off': A.max(-1), 'on': B.max(-1)} | {pathlib.Path(p).stem: load(p).max(-1) for p in sys.argv[4:]}
        far = ndi.uniform_filter(arms['off'], 65)
        ground = ndi.binary_erosion(far < .02, iterations=40)                       # judged on the unset arm: 65 px mean under 0.02 nits
        body = ndi.binary_dilation(far > 1, iterations=20) & ~ground
        print('open ground %d px, body %d px' % (ground.sum(), body.sum()))
        for n, a in arms.items():
            g = a[ground]
            print('%-10s ground not black %d px, over 0.05 nits %d, over 0.5 nits %d, brightest %.2f | body exactly black %d px, under 0.05 nits %d' % (
                n, (g > 0).sum(), (g > .05).sum(), (g > .5).sum(), g.max(), (a[body] == 0).sum(), (a[body] < .05).sum()))
        d = np.abs(arms['on'] - arms['off'])
        for t in (.5, 2, 10):
            q = d > t
            print('pixels that move by over %g nits: %d (ground %d, body %d)' % (t, q.sum(), (q & ground).sum(), (q & body).sum()))
