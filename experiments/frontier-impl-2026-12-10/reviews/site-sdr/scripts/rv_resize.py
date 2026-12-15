"""The lane's proposed cure for the resize, emulated (review of site-sdr). Reads only; writes crops and JSON.

Arms at each size, all from Strehl's SDR export decoded by Pillow to 8 bits as the site does:
  gamma   today's resize (Pillow LANCZOS on sRGB codes, to 3200 then to the size): what the new script does
  lin-lz  the lane's cure: linear light, Pillow LANCZOS per channel in float ('F'), clipped, 8-bit sRGB
  lin-bc  the same with Pillow BICUBIC (a softer kernel, less ringing)
Reference: the 10-bit export reduced by an area average in linear light (rv_measure.area).
Measures: light ratio; median per-pixel luminance ratio in mid-tones; share of lit pixels at least 25 %
darker than the reference (dark halos and lost texture) and at least 25 % brighter (overshoot).
Crops: reference | gamma | lin-lz | lin-bc, native, the window with most bright detail.

  python rv_resize.py OUT TAG...
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv_crops import window  # noqa: E402
from rv_measure import S, W709, area, dec, enc, read  # noqa: E402


def lin_resize(img8, size, flt):
    lin = dec(np.asarray(img8).astype(np.float32) / 255)
    out = np.dstack([np.asarray(Image.fromarray(np.ascontiguousarray(lin[..., c]), 'F').resize(size, flt))
                     for c in range(3)])
    return Image.fromarray(np.round(enc(out) * 255).astype(np.uint8), 'RGB'), float(out.min()), float(out.max())


def main():
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    rows = {}
    for tag in sys.argv[2:]:
        code, top = read(S / 'dev' / tag / 'sdr.avif')
        full = dec(code.astype(np.float32) / top)
        src8 = Image.fromarray(np.round(enc(full) * 255).astype(np.uint8), 'RGB'); del code
        big = (3200, round(src8.size[1] * 3200 / src8.size[0]))
        frames = {'gamma': src8.resize(big, Image.LANCZOS)}
        extremes = {}
        for k, f in (('lin-lz', Image.LANCZOS), ('lin-bc', Image.BICUBIC)):
            frames[k], lo, hi = lin_resize(src8, big, f)
            extremes[k + '-3200'] = [lo, hi]
        for size, edge in (('thumb', 640), ('medium', 1600), ('large', 3200)):
            w, h = edge, round(big[1] * edge / 3200)
            ref = area(full, (w, h)); lr = ref @ W709
            arms = {}
            for k, fr in frames.items():
                if size == 'large':
                    a = fr
                elif k == 'gamma':
                    a = fr.resize((w, h), Image.LANCZOS)
                else:
                    a, lo, hi = lin_resize(fr, (w, h), Image.LANCZOS if k == 'lin-lz' else Image.BICUBIC)
                    extremes[f'{k}-{size}'] = [lo, hi]
                arms[k] = np.asarray(a)
            lit = lr > 0.005
            mid = (lr > 0.01) & (lr < 0.7)
            res = {}
            for k, a8 in arms.items():
                la = dec(a8.astype(np.float32) / 255) @ W709
                q = la[lit] / lr[lit]
                res[k] = {'light': float(la.mean() / lr.mean()), 'mid': float(np.median(la[mid] / lr[mid])),
                          'darker25_pct': float(100 * (q < 0.75).mean()), 'brighter25_pct': float(100 * (q > 1.25).mean())}
            rows[f'{tag}-{size}'] = res
            print(tag, size, json.dumps(res), flush=True)
            if size != 'large':
                (x, y), sx, sy = window(lr, 400)
                r8 = np.round(enc(ref) * 255).astype(np.uint8)
                gap = np.full((sy, 6, 3), 128, np.uint8)
                parts = [r8[y:y + sy, x:x + sx]]
                for k in ('gamma', 'lin-lz', 'lin-bc'):
                    parts += [gap, arms[k][y:y + sy, x:x + sx]]
                Image.fromarray(np.hstack(parts), 'RGB').save(
                    out / f'rv-resize-{tag}-{size}-x{x}-y{y}-s{max(sx, sy)}-area-vs-gamma-vs-linlanczos-vs-linbicubic.png')
        rows[f'{tag}-extremes'] = extremes
        del full
    (out / 'resize.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
