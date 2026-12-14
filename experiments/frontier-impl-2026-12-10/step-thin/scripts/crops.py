"""Lane step-thin: native and Web crops of several renders at the same places, one display transform for all.

  python -I crops.py <prefix> <out dir> <ref tag> <tag,tag,...> <place spec> [<place spec> ...]

place spec: name:roi:y:x  (the centre on the reference's ROI grid, master px), chosen by rule in places.py before
any crop is looked at.
Native: 384 px crops of each render's linear master ROI, cut at the render's placement on the reference (whole
pixels, from the pair's fitted affine in results/<prefix>/pair-<ref>-<tag>.json), through the stack's one display
transform: gain g (results/<prefix>/select.json, the whole stack's subject p99.5 luminance to 0.9), clip, sRGB
curve, 8 bit. Panels left to right in the order given, 4 px black gaps.
Web: each render's whole linear master resized to 2546 px (Mitchell, linear light; extract.py), the same gain, then
the owner's Web preset's output sharpening as the desktop applies it (the review's emulation: gaussian radius 0.8 px
on sRGB-coded luminance, amount 0.5, threshold 0.016, gain clamped to 0.5..2), sRGB, 8 bit; 384 px around the same
place scaled to the Web size. An SDR emulation of the look, not the owner's HDR AVIF file.
Writes <out dir>/<prefix>-<name>-full.png and -web.png and crops.json (origins and sizes of every panel).
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tiles as TL

SCR = pathlib.Path('C:/strehl-scratch/impl/step-thin')
OUT = SCR / 'out'
RES = SCR / 'results'
S = 384


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def lin(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def gaussian(radius):
    r = int(np.ceil(3 * radius))
    x = np.arange(-r, r + 1)
    k = np.exp(-0.5 * (x / radius) ** 2)
    return k / k.sum()


def blur(img, k):
    r = len(k) // 2
    p = np.pad(img, r, mode='edge')
    rows = sum(k[i] * p[r:-r, i:i + img.shape[1]] for i in range(len(k)))
    p2 = np.pad(rows, ((r, r), (0, 0)), mode='edge')
    return sum(k[i] * p2[i:i + img.shape[0], :] for i in range(len(k)))


def web_display(small, g):
    small = np.clip(g * small.astype(np.float32), 0, None)
    Y = small @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    coded = srgb(np.minimum(Y, 1))
    b = blur(coded, gaussian(0.8))
    detail = coded - b
    cored = np.sign(detail) * np.maximum(np.abs(detail) - 0.016, 0)
    target = lin(np.clip(coded + 0.5 * cored, 0, None))
    gain = np.where(Y > 1e-6, np.clip(target / np.maximum(Y, 1e-6), 0.5, 2.0), 1.0)
    gain = np.where(cored == 0, 1.0, gain)
    return srgb(small * gain[..., None])


def geom(prefix, ref, tag, roi):
    if tag == ref:
        return dict(cy=[0, 0, 0], cx=[0, 0, 0])
    p = json.loads((RES / prefix / ('pair-%s-%s.json' % (ref, tag))).read_text())
    return p['rois'][str(roi)]['geom']


def main(prefix, outdir, ref, tags, specs):
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    g = json.loads((RES / prefix / 'select.json').read_text())['meta']['gain']
    tags = tags.split(',')
    meta = {}
    places = []
    for s in specs:
        name, roi, y, x = s.split(':')
        places.append((name, int(roi), int(y), int(x)))
    webs = {}
    for name, roi, cy, cx in places:
        ims, m = [], {}
        for t in tags:
            X = np.load(OUT / t / ('roi%d.npy' % roi))
            gm = geom(prefix, ref, t, roi)
            sy, sx = TL.shift_at(gm, cy, cx)
            y0 = max(0, min(X.shape[0] - S, cy - S // 2 + int(round(sy))))
            x0 = max(0, min(X.shape[1] - S, cx - S // 2 + int(round(sx))))
            c = X[y0:y0 + S, x0:x0 + S].astype(np.float32)
            ims.append((srgb(g * c) * 255 + 0.5).astype(np.uint8))
            ro = json.loads((OUT / t / 'extract.json').read_text())['rois'][roi]
            m[t] = dict(origin_master_yx=[ro[0] + y0, ro[1] + x0], size=S)
        gap = np.zeros((S, 4, 3), np.uint8)
        row = []
        for i, im in enumerate(ims):
            row += ([gap] if i else []) + [im]
        Image.fromarray(np.concatenate(row, 1)).save(outdir / ('%s-%s-full.png' % (prefix, name)))
        meta['%s-full' % name] = dict(centre_ref_roi=[roi, cy, cx], gain=g, panels=tags, crops=m)
        # Web
        ims, m = [], {}
        for t in tags:
            if t not in webs:
                webs[t] = web_display(np.load(OUT / t / 'web.npy'), g)
            ex = json.loads((OUT / t / 'extract.json').read_text())
            f = ex['web_scale']
            ro = ex['rois'][roi]
            gm = geom(prefix, ref, t, roi)
            sy, sx = TL.shift_at(gm, cy, cx)
            wy, wx = int(round((ro[0] + cy + sy) * f)), int(round((ro[1] + cx + sx) * f))
            W = webs[t]
            y0 = max(0, min(W.shape[0] - S, wy - S // 2))
            x0 = max(0, min(W.shape[1] - S, wx - S // 2))
            ims.append((np.clip(W[y0:y0 + S, x0:x0 + S], 0, 1) * 255 + 0.5).astype(np.uint8))
            m[t] = dict(origin_web_yx=[y0, x0], size=S, web_scale=f)
        row = []
        for i, im in enumerate(ims):
            row += ([gap] if i else []) + [im]
        Image.fromarray(np.concatenate(row, 1)).save(outdir / ('%s-%s-web.png' % (prefix, name)))
        meta['%s-web' % name] = dict(centre_ref_roi=[roi, cy, cx], gain=g, panels=tags, crops=m)
        print(name, 'done', flush=True)
    p = outdir / 'crops.json'
    old = json.loads(p.read_text()) if p.exists() else {}
    old.update({'%s-%s' % (prefix, k): v for k, v in meta.items()})
    p.write_text(json.dumps(old, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
