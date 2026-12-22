"""qf-unionnoise: native crops of finished pictures side by side, places chosen by rule, and the finish lane's noise measure.

    python -B crops.py measure <out.json> <tag> [<tag> ...]      runs/<tag>/hdr.avif decoded in lum/<tag>-hdr.npy
    python -B crops.py places  <out.json>                        from p1, p2 (never from an average or the union)
    python -B crops.py draw    <places.json> <out dir> <tag> [<tag> ...]

`measure`: the finish lane's figure word for word (darknoise.py): 32 px blocks, luminance less its blur of 1 px, robust deviation over the
block's median light, 10th percentile of the blocks of one brightness, each picture's own blocks; and the same with the blocks fixed by pass 1's
light and by how flat they are in pass 2, for the same blocks in every picture.
`places`: 400 px windows. dark: the flattest window at 0.4 to 3 nits; dark-2: the next one over 1,200 px away; glints: the most separate points
over 60 nits in surroundings under 3 nits; detail: the most fine detail that passes 1 and 2 share, over the light, at 3 to 60 nits; the eye:
the same inside the upper eye.
`draw`: one display transform for all panels: Rec.2020 to sRGB, white at 203 nits, clipped, sRGB coded; `-2ev` files at four times the light."""
import json
import pathlib
import sys

import cv2
import numpy as np

sys.dont_write_bytecode = True
import noise

ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-unionnoise')
C = 400
M709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]], np.float32)


def y(tag):
    return np.load(ROOT / 'lum' / (tag + '-hdr.npy'))


def measure(out, tags):
    p1, p2 = y('p1'), y('p2')
    m1 = noise.med(p1)
    H = lambda v: v - noise.blur(v, 1)
    flat = noise.rsd(H(p2)) / np.maximum(noise.med(p2), 1e-9)
    ok = noise.inside(p1.shape)
    res = {}
    for t in tags:
        v = y(t)
        s, m = noise.rsd(H(v)), noise.med(v)
        b = (noise.blocks(v) > 0).all(2) & ok
        r = {}
        for lo, hi in noise.CLASSES[1:]:
            own = b & (m >= lo) & (m < hi)
            k = ok & (m1 >= lo) & (m1 < hi)
            g = k & (flat <= np.percentile(flat[k], 10))
            r['%g to %g nits' % (lo, hi)] = {'finish lane, %': round(100 * float(np.percentile((s / np.maximum(m, 1e-9))[own], 10)), 2),
                                             'same blocks, %': round(100 * float(np.median(s[g] / np.maximum(m1[g], 1e-9))), 2)}
        res[t] = r
        print('%-6s' % t, ' | '.join('%s %.2f, %.2f' % (n, *q.values()) for n, q in r.items()))
    json.dump(res, open(out, 'w', newline='\n'), indent=1)


def places(out):
    a, b = y('p1'), y('p2')
    n = 32
    m = noise.med(a)
    ok = noise.inside(a.shape)
    ok[:12] = ok[-12:] = False
    ok[:, :12] = ok[:, -12:] = False
    F = lambda v: v - noise.blur(v, 1)
    k = C // n                                                    # blocks across a window, 12.5 rounded down
    box = lambda v: cv2.boxFilter(v.astype(np.float64), -1, (k, k), normalize=True, borderType=cv2.BORDER_REFLECT)
    allin = box(ok) > .999
    shared = np.maximum(noise.cov(F(a), F(b)), 0) / np.maximum(m, .05) ** 2
    top = (a == cv2.dilate(a, np.ones((9, 9), np.uint8))) & (a > 60)
    pts = noise.blocks(top.astype(np.float32)).sum(2)
    eye = np.zeros_like(ok)
    eye[950 // n:1500 // n, 6950 // n:7700 // n] = True
    flat = noise.rsd(F(b)) / np.maximum(m, 1e-9)
    dark = (m >= .4) & (m < 3)
    res = {}

    def best(name, score, where, away=()):
        q = np.where(where & allin, score, -np.inf)
        for u, v in away:
            yy, xx = np.mgrid[:q.shape[0], :q.shape[1]]
            q[np.hypot(yy - v, xx - u) * n < 1200] = -np.inf
        v, u = np.unravel_index(np.argmax(q), q.shape)
        res[name] = {'x0': int(u * n + n // 2 - C // 2), 'y0': int(v * n + n // 2 - C // 2), 'score': float(q[v, u]), 'light, nits': float(np.median(m[v - 5:v + 6, u - 5:u + 6]))}
        return u, v
    d = box(dark) > .97
    p = best('dark', -box(np.minimum(flat, 1)), d)
    best('dark-2', -box(np.minimum(flat, 1)), d, (p,))
    best('glints', box(np.minimum(pts, 6)), box(m < 3) > .8)
    q = np.minimum(shared, np.percentile(shared[ok], 99.5))
    p = best('detail', box(q), box((m > 3) & (m < 60)) > .97)
    best('detail-2', box(q), box((m > 3) & (m < 60)) > .97, (p,))
    best('eye', box(q), box(eye) > .97)
    json.dump(res, open(out, 'w', newline='\n'), indent=1)
    print(json.dumps(res, indent=1))


def draw(places_json, out, tags):
    import imagecodecs
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    P = json.load(open(places_json))
    m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
    p = (np.arange(1024) / 1023.) ** (1 / m2)
    lut = (10000 * (np.maximum(p - c1, 0) / (c2 - c3 * p)) ** (1 / m1)).astype(np.float32)
    panel = {}
    for t in tags:
        a = imagecodecs.avif_decode((ROOT / 'runs' / t / 'hdr.avif').read_bytes())
        for n, w in P.items():
            panel[n, t] = lut[a[w['y0']:w['y0'] + C, w['x0']:w['x0'] + C]] @ M709.T / 203
    cap = []
    for n, w in P.items():
        for ev in ((0, 2) if n.startswith('dark') or n == 'glints' else (0,)):
            row = []
            for t in tags:
                v = np.clip(panel[n, t] * 2 ** ev, 0, 1)
                row += [np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055), np.ones((C, 6, 3), np.float32)]
            im = (np.concatenate(row[:-1], 1) * 255 + .5).astype(np.uint8)
            f = '%s_%s_x%d_y%d_%d%s.png' % (n, '-'.join(tags), w['x0'], w['y0'], C, '_2ev' if ev else '')
            cv2.imwrite(str(out / f), im[..., ::-1])
            cap.append('%s: %s, left to right; origin (%d, %d) on the common grid, 400 px a panel, not resampled%s.' % (
                f, ', '.join(tags), w['x0'], w['y0'], ', two stops up' if ev else ''))
    with open(out / 'captions.txt', 'a', encoding='utf-8', newline='\n') as h:
        h.write('\n'.join(cap) + '\n')


if __name__ == '__main__':
    cv2.setNumThreads(6)
    v, a = sys.argv[1], sys.argv[2:]
    measure(a[0], a[1:]) if v == 'measure' else places(a[0]) if v == 'places' else draw(a[0], a[1], a[2:])
