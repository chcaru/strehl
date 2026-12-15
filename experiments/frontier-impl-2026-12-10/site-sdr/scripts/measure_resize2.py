"""Lane site-sdr round 2, item 4: the SDR sizes from Strehl's SDR export, resized two ways by the build
itself, against the owner's export reduced by an area average in linear light (the review's reference).

Arms, both built by the round-2 script from the same pairs (`staging-lin`: the default, BICUBIC in linear
light from the full frame; `staging-off`: PHOTOS_SDR_LINEAR=off, round 1's LANCZOS on sRGB codes).
Reference per arm and size: the 10-bit export decoded to linear light and reduced with Pillow's BOX
filter to that file's exact grid (the review's rv_measure.area).

Measures, after the review's estimators (rv_measure.py), and in this order:
- ground first: over blocks of the export that are exactly black (eroded 2 px at the size), the per cent
  exactly black in the size and the largest code;
- flat-ground control for the overshoot count: the same count over the ground must be 0;
- light (mean linear luminance), mid (median per-pixel ratio, reference 0.01 to 0.7, off the ground),
  bright (mean over reference above 0.35), chroma (median OKLab chroma over one fixed lit set);
- overshoot: lit pixels at least 25 % brighter than the reference, overall and in a 3-pixel band of
  ground beside the subject (halos on black); undershoot: at least 25 % darker;
- detail at medium: mean squared Laplacian of coded luminance in the hair and glint windows, for the two
  arms, the reference and Strehl's own 1600 px Web renditions (dev/<tag>/web1600-*.tiff). It can be
  fooled by noise and by halos; it is not a quality score.
Controls of the overshoot count: a field of 1-pixel white dots on black reduced 2.5 times by linear
LANCZOS must show overshoot beside them; the same by BOX must not.
Crops (native, at most 400 px a panel, 6 grey pixels apart, sRGB codes as decoded):
area | round 1 | linear bicubic at thumb and medium, in the glint and hair windows of rois.json; at
medium also Strehl's Web rendition without and with sharpening.

  python measure_resize2.py <rois.json>
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
import scipy.ndimage as ndi
import tifffile
from PIL import Image
import pillow_avif  # noqa: F401

S = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr')
R2 = S / 'round2'
OUT = pathlib.Path(__file__).resolve().parents[1] / 'pictures-r2'
RES = pathlib.Path(__file__).resolve().parents[1] / 'results-r2'
W709 = np.array([0.2126, 0.7152, 0.0722], np.float32)
ARMS = {'off': ('repo-new-off', 'staging-off'), 'lin': ('repo-new-lin', 'staging-lin')}


def dec(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def enc(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055).astype(np.float32)


def area(lin, size, flt=Image.BOX):
    return np.dstack([np.asarray(Image.fromarray(np.ascontiguousarray(lin[..., c]), 'F').resize(size, flt))
                      for c in range(lin.shape[2])])


def chroma(lin):
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]], np.float32)
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]], np.float32)
    lab = np.cbrt(np.clip(lin @ m1.T, 0, None)) @ m2.T
    return np.hypot(lab[..., 1], lab[..., 2])


def tier(arm, tag, size):
    repo, staging = ARMS[arm]
    m = json.loads((R2 / repo / 'app' / 'src' / 'data' / 'photos.json').read_text(encoding='utf-8'))
    p = next(p for a in m['albums'] if a['id'] == 'pairs' for p in a['photos'] if p['id'] == tag)
    path = R2 / staging / 'pairs' / tag / f'{size}.{p["sizes"][size]["hash"]}.avif'
    with Image.open(path) as im:
        return np.asarray(im.convert('RGB')), p['sizes'][size]['bytes']


def detail(coded):
    lap = ndi.laplace(coded @ W709)[1:-1, 1:-1]
    return float((lap ** 2).mean())


def window(shape, fx, fy, side):
    h, w = shape[:2]
    side = min(side, h, w)
    x = max(0, min(int(round(fx * w - side / 2)), w - side))
    y = max(0, min(int(round(fy * h - side / 2)), h - side))
    return x, y, side


def controls():
    rng = np.random.default_rng(7)
    dots = np.zeros((500, 500, 3), np.float32)
    dots[rng.integers(5, 495, 400), rng.integers(5, 495, 400)] = 1.0
    ref = area(dots, (200, 200))
    out = {}
    for name, flt in (('linear LANCZOS', Image.LANCZOS), ('linear BICUBIC', Image.BICUBIC), ('BOX', Image.BOX)):
        a = np.clip(area(dots, (200, 200), flt), 0, 1)
        ground = erode(ref.max(-1) == 0, 1)
        lit = (ref @ W709) > 0.005
        out[name] = {'nonzero_on_ground_pct': float(100 * (a[ground].max(-1) > 0.5 / 255).mean()),
                     'light_ratio': float((a @ W709).mean() / (ref @ W709).mean()),
                     'lit_brighter25_pct': float(100 * (((a @ W709)[lit] / (ref @ W709)[lit]) > 1.25).mean())}
    return out


def erode(mask, r):
    return ndi.binary_erosion(mask, iterations=r) if r else mask


def main():
    rois = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
    OUT.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    result = {'controls': controls(), 'photos': {}}
    print('controls', json.dumps(result['controls']), flush=True)
    for tag, roi in rois.items():
        code = imagecodecs.avif_decode((S / 'dev' / tag / 'sdr.avif').read_bytes())[..., :3]
        full = dec(code.astype(np.float32) / (1023.0 if code.dtype == np.uint16 else 255.0))
        del code
        black = (full.max(axis=2) == 0).astype(np.float32)
        rows = {}
        for size in ('thumb', 'medium', 'large'):
            arms = {k: tier(k, tag, size) for k in ARMS}
            row = {}
            refs = {}
            for k, (a8, nbytes) in arms.items():
                h, w = a8.shape[:2]
                if (w, h) not in refs:
                    blk = np.asarray(Image.fromarray(black, 'F').resize((w, h), Image.BOX)) >= 0.9999
                    refs[(w, h)] = (area(full, (w, h)), erode(blk, 2), blk)
                ref, ground, blk = refs[(w, h)]
                al = dec(a8.astype(np.float32) / 255)
                la, lr = al @ W709, ref @ W709
                lit = lr > 0.005
                mid = (lr > 0.01) & (lr < 0.7) & ~ground
                bright = lr > 0.35
                band = blk & ~erode(blk, 3)  # ground within 3 px of the subject
                q = la[lit] / lr[lit]
                g = a8[ground]
                row[k] = {
                    'w': w, 'h': h, 'bytes': nbytes,
                    'ground_black_pct': float(100 * (g.max(-1) == 0).mean()) if g.size else None,
                    'ground_max_code': int(g.max()) if g.size else None,
                    'ground_overshoot_pct': float(100 * (la[ground] > 0.5 / 255).mean()) if g.size else None,
                    'light': float(la.mean() / lr.mean()),
                    'mid': float(np.median(la[mid] / lr[mid])),
                    'bright': float(la[bright].mean() / lr[bright].mean()) if bright.any() else None,
                    'chroma': float(np.median(chroma(al)[lit]) / np.median(chroma(ref)[lit])),
                    'brighter25_pct': float(100 * (q > 1.25).mean()),
                    'darker25_pct': float(100 * (q < 0.75).mean()),
                    'band_px': int(band.sum()),
                    'band_max_code': int(a8[band].max()) if band.any() else None,
                    'band_mean_code': float(a8[band].mean()) if band.any() else None,
                    'band_ref_mean_code': float((enc(ref[band]) * 255).mean()) if band.any() else None,
                }
            if size in ('thumb', 'medium'):
                for wname in ('glints', 'hairs'):
                    fx, fy = roi[wname]
                    off, lin = arms['off'][0], arms['lin'][0]
                    x, y, side = window(lin.shape, fx, fy, 400)
                    ref8 = np.round(enc(refs[(lin.shape[1], lin.shape[0])][0]) * 255).astype(np.uint8)
                    panels = [ref8[y:y + side, x:x + side], off[y:y + side, x:x + side], lin[y:y + side, x:x + side]]
                    names = 'area-vs-round1-vs-linbicubic'
                    if size == 'medium':
                        for t in ('web1600-plain.tiff', 'web1600-sharp.tiff'):
                            web = tifffile.imread(str(S / 'dev' / tag / t))[..., :3].astype(np.float32) / 65535
                            panels.append(np.round(web[y:y + side, x:x + side] * 255).astype(np.uint8))
                        names += '-vs-strehlweb-plain-vs-strehlweb'
                        row.setdefault('detail', {})[wname] = {
                            k: detail(p.astype(np.float32) / 255) for k, p in
                            zip(('area', 'round1', 'lin', 'web_plain', 'web'), panels)}
                    gap = np.full((side, 6, 3), 90, np.uint8)
                    parts = []
                    for p in panels:
                        parts += [p, gap]
                    fname = f'{tag}-{size}-{wname}-x{x}-y{y}-s{side}-{names}.png'
                    Image.fromarray(np.hstack(parts[:-1])).save(OUT / fname)
                    row.setdefault('crops', []).append(fname)
            rows[size] = row
            print(tag, size, json.dumps({k: {kk: (round(vv, 4) if isinstance(vv, float) else vv)
                                             for kk, vv in v.items() if kk not in ('crops',)}
                                         for k, v in row.items() if k in ARMS}), flush=True)
            if 'detail' in row:
                print(tag, size, 'detail', json.dumps({w: {k: round(v, 5) for k, v in d.items()}
                                                       for w, d in row['detail'].items()}), flush=True)
        result['photos'][tag] = rows
        del full
    (RES / 'resize2.json').write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
