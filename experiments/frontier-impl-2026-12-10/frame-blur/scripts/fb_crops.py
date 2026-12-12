"""Lane frame-blur: native crops of the masters at one place chosen by rule, lettered panels, one display transform.

  python fb_crops.py <out.png> <place.json> <ref tag> <panel spec> [...]

Panel spec: <tag> or <tag>@usm=<amount> (the blind unsharp mask of fb_picture.py on that master).
Place (rule, on the reference only, before any arm is looked at): among the subject's 512 px grid tiles (as
fb_picture.py), the one with the most B2 power in the y sector (detail that varies along y, which a smear along y
removes); the crop is the 384 x 384 square at the tile's centre. Each other master is cut at the reference's origin
moved by its integer shift against the reference (phase correlation of a 1024 px green window there).
Display transform, one for every panel: linear RGB / the reference's 99.9th-percentile luma inside the crop, clipped
to 1, the sRGB curve. Panels A, B, ... left to right, 6 px white gaps, the letter in the top-left corner.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

import fb_picture as fp

C = 384
OUT = fp.OUT


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def shift(ref, img):
    a = ref - ref.mean()
    b = img - img.mean()
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    r = np.fft.fft2(a * w) * np.conj(np.fft.fft2(b * w))
    c = np.fft.ifft2(r / np.maximum(np.abs(r), 1e-12)).real
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    n = c.shape[0]
    return (iy if iy <= n // 2 else iy - n), (ix if ix <= n // 2 else ix - n)


def main():
    out, placep, ref_tag, panels = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    mus, sp = fp.spectra(ref_tag)
    cls = fp.classes(mus, sp)
    m = tifffile.memmap(str(OUT / ref_tag / 'master.tiff'))
    h, w = m.shape[:2]
    g = fp.grid(h, w)
    yp = fp.arr(sp, 'B2', 'y')
    i = int(cls['subject'][np.argmax(yp[cls['subject']])])
    ty, tx = g[i]
    cy, cx = ty + fp.T // 2, tx + fp.T // 2
    oy, ox = cy - C // 2, cx - C // 2
    refwin = np.asarray(m[cy - 512:cy + 512, cx - 512:cx + 512, 1], np.float32)
    refcrop = np.asarray(m[oy:oy + C, ox:ox + C, :], np.float32)
    luma = refcrop @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    scale = float(np.percentile(luma, 99.9))
    tiles = []
    record = dict(ref=ref_tag, tile=[ty, tx], centre=[cy, cx], size=C, scale=scale, panels=[])
    for k, spec in enumerate(panels):
        tag, _, usm = spec.partition('@usm=')
        mm = tifffile.memmap(str(OUT / tag / 'master.tiff'))
        win = np.asarray(mm[cy - 512:cy + 512, cx - 512:cx + 512, 1], np.float32)
        dy, dx = (0, 0) if tag == ref_tag else shift(refwin, win)
        y0, x0 = oy - dy, ox - dx
        crop = np.asarray(mm[y0 - 16:y0 + C + 16, x0 - 16:x0 + C + 16, :], np.float32)
        if usm:
            a = float(usm)
            crop = np.stack([crop[..., c] + a * (crop[..., c] - gaussian_filter(crop[..., c], 1.0)) for c in range(3)], -1)
        crop = crop[16:16 + C, 16:16 + C]
        tiles.append((srgb(crop / scale) * 255 + 0.5).astype(np.uint8))
        record['panels'].append(dict(letter=chr(65 + k), spec=spec, origin_yx=[int(y0), int(x0)], shift_yx=[int(dy), int(dx)]))
    gap = 6
    canvas = Image.new('RGB', (len(tiles) * C + (len(tiles) - 1) * gap, C), 'white')
    d = ImageDraw.Draw(canvas)
    for k, t in enumerate(tiles):
        canvas.paste(Image.fromarray(t), (k * (C + gap), 0))
        x = k * (C + gap) + 6
        d.rectangle([x - 2, 4, x + 12, 20], fill='black')
        d.text((x + 1, 6), chr(65 + k), fill='white')
    canvas.save(out)
    pathlib.Path(placep).write_text(json.dumps(record, indent=1))
    print(json.dumps(record))


if __name__ == '__main__':
    main()
