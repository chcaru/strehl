"""Reviewer's own measure of the site's SDR sizes (review of lane site-sdr). Reads only.

Reference per size: Strehl's full-size SDR export, decoded at 10 bits (libavif via imagecodecs),
reduced to the size's exact pixel grid by an area average in linear light (Pillow BOX on float32).
That is what the owner's SDR rendition holds at that size with no loss of light from the resize,
so the ratios below separate the rendition from the resize. Arms: "today" (the site's tone map of
the HDR export, the lane's old-script build), "new" (the lane's new-script build), and "gamma"
(the reference reduced instead by Pillow LANCZOS on 8-bit coded values, as the new path does,
without AVIF; the resize alone).

Measures, each over the size's grid:
- ground: over the export's exactly black ground (fully black block, eroded 2 px), per cent of
  pixels exactly (0,0,0) and the largest code;
- light: ratio of mean linear luminance (whole frame);
- mid: median per-pixel luminance ratio where the reference is between 0.01 and 0.7 (no ground,
  no clip): the tone curve, not the fine detail;
- bright: ratio of mean luminance over pixels where the reference is above 0.35 (glints, hairs);
- chroma: ratio of median OKLab chroma over lit pixels (reference luminance above 0.005).
Controls first (on the new medium of the first photograph): gain 0.8, desaturation to 0.8,
3 codes lifted, and a synthetic field of 1-pixel white dots on black reduced both ways.

  python rv_measure.py OUT.json TAG...
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image

S = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr')
W709 = np.array([0.2126, 0.7152, 0.0722], np.float32)


def dec(code):
    return np.where(code <= 0.04045, code / 12.92, ((code + 0.055) / 1.055) ** 2.4).astype(np.float32)


def enc(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055).astype(np.float32)


def read(path):
    a = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())[..., :3]
    top = 1023.0 if a.dtype == np.uint16 else 255.0
    return a, top


def area(lin, size):
    return np.dstack([np.asarray(Image.fromarray(np.ascontiguousarray(lin[..., c]), 'F').resize(size, Image.BOX))
                      for c in range(lin.shape[2])])


def oklab_chroma(lin):
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]], np.float32)
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]], np.float32)
    lms = np.cbrt(np.clip(lin @ m1.T, 0, None))
    lab = lms @ m2.T
    return np.hypot(lab[..., 1], lab[..., 2])


def measures(arm_lin, arm_code, ref_lin, ground):
    la, lr = arm_lin @ W709, ref_lin @ W709
    mid = (lr > 0.01) & (lr < 0.7) & ~ground
    bright = lr > 0.35
    lit = lr > 0.005
    out = {
        'light': float(la.mean() / lr.mean()),
        'mid': float(np.median(la[mid] / lr[mid])) if mid.any() else None,
        'bright': float(la[bright].mean() / lr[bright].mean()) if bright.any() else None,
        'bright_px': int(bright.sum()),
        'chroma': float(np.median(oklab_chroma(arm_lin)[lit]) / np.median(oklab_chroma(ref_lin)[lit])),
    }
    if ground.any():
        g = arm_code[ground]
        out['ground_black_pct'] = float(100 * (g.max(axis=1) == 0).mean())
        out['ground_max_code'] = int(g.max())
        out['ground_px'] = int(ground.sum())
    return out


def erode(mask, r):
    m = mask.copy()
    for _ in range(r):
        n = m.copy()
        n[1:, :] &= m[:-1, :]; n[:-1, :] &= m[1:, :]; n[:, 1:] &= m[:, :-1]; n[:, :-1] &= m[:, 1:]
        m = n
    return m


def tier_files(staging, tag):
    d = S / staging / 'pairs' / tag
    return {p.name.split('.')[0]: p for p in d.glob('*.avif')}


def main():
    out_path = pathlib.Path(sys.argv[1])
    result = {'controls': None, 'photos': {}}
    for tag in sys.argv[2:]:
        code, top = read(S / 'dev' / tag / 'sdr.avif')
        full = dec(code.astype(np.float32) / top)
        del code
        black = (full.max(axis=2) == 0).astype(np.float32)
        today, new = tier_files('staging-old-p', tag), tier_files('staging-new-p', tag)
        rows = {}
        for size in ('thumb', 'medium', 'large'):
            t8, _ = read(today[size]); n8, _ = read(new[size])
            h, w = n8.shape[:2]
            refs = {}

            def ref_for(shape):
                hh, ww = shape[:2]
                if (ww, hh) not in refs:
                    refs[(ww, hh)] = (area(full, (ww, hh)), erode(np.asarray(
                        Image.fromarray(black, 'F').resize((ww, hh), Image.BOX)) >= 0.9999, 2))
                return refs[(ww, hh)]
            ref, ground = ref_for(n8.shape)
            # The new path's resize alone, without AVIF: LANCZOS on 8-bit codes (via the 3200 frame).
            src8 = Image.fromarray(np.round(enc(full) * 255).astype(np.uint8), 'RGB')
            big = (3200, round(src8.size[1] * 3200 / src8.size[0]))
            g = src8.resize(big, Image.LANCZOS)
            if size != 'large':
                g = g.resize((w, h), Image.LANCZOS)
            g8 = np.asarray(g)
            row = {'w': w, 'h': h, 'today_wh': [t8.shape[1], t8.shape[0]],
                   'bytes_today': today[size].stat().st_size, 'bytes_new': new[size].stat().st_size}
            for label, a8 in (('today', t8), ('new', n8), ('gamma', g8)):
                r, gm = ref_for(a8.shape)
                row[label] = measures(dec(a8.astype(np.float32) / 255), a8, r, gm)
            row['new_vs_gamma_mean_abs_code'] = float(np.abs(n8.astype(np.int16) - g8.astype(np.int16)).mean())
            rows[size] = row
            if result['controls'] is None and size == 'medium':
                nl = dec(n8.astype(np.float32) / 255)
                y = (nl @ W709)[..., None]
                lifted = np.clip(n8.astype(np.int16) + 3, 0, 255)
                dots = np.zeros((1200, 1200, 3), np.float32); dots[::5, ::5] = 1.0
                dots8 = Image.fromarray(np.round(enc(dots) * 255).astype(np.uint8), 'RGB').resize((480, 480), Image.LANCZOS)
                dl = dec(np.asarray(dots8).astype(np.float32) / 255)
                result['controls'] = {
                    'gain_0.8': measures(nl * 0.8, n8, ref, ground),
                    'desat_0.8': measures(y + 0.8 * (nl - y), n8, ref, ground),
                    'lifted_3_codes': measures(dec(lifted.astype(np.float32) / 255), lifted, ref, ground),
                    'dots_gamma_lanczos_light_vs_area': float((dl @ W709).mean() / (area(dots, (480, 480)) @ W709).mean()),
                }
            print(tag, size, json.dumps({k: row[k] for k in ('today', 'new', 'gamma')}), flush=True)
        result['photos'][tag] = rows
        del full
    out_path.write_text(json.dumps(result, indent=1), encoding='utf-8')
    print(json.dumps(result['controls'], indent=1))


if __name__ == '__main__':
    main()
