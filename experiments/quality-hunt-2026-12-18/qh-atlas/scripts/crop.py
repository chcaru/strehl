"""Lane qh-atlas: native crops with one fixed display transform.

  python -I crop.py <out.png> <transform> <x> <y> <w> <h> <image> [<image> ...]

Several images are placed side by side (same origin and size), 4 px white rule between. Images: an HDR AVIF
(PQ codes), a master TIFF (BT.709 linear float, converted to Rec.2020 for the same transform) or a 16-bit TIFF
photograph (sRGB coded; shown as coded, transform ignored except the gain words).

Transforms (fixed; written in every caption):
  T1  rel = PQ -> nits / 203; Rec.2020 -> Rec.709 linear; knee: identity to 0.8, then 0.8 + 0.2 *
      (1 - exp(-(x - 0.8) / 0.8)); sRGB encode; 8 bit. The picture as an SDR display would show its body.
  T2  as T1 after x16 (4 stops up): the ground, glow and specks.
  T3  as T1 after x1/4 (2 stops down): highlights.
  zN  suffix: nearest-neighbour enlargement xN for viewing only (e.g. T1z2).
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from atlas import pq_to_rel  # noqa: E402

M2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]],
                        np.float32)
M709_TO_2020 = np.linalg.inv(M2020_TO_709).astype(np.float32)


def read_region(path, x, y, w, h):
    p = str(path)
    if p.lower().endswith('.avif'):
        import imagecodecs
        a = imagecodecs.avif_decode(pathlib.Path(p).read_bytes())[y:y + h, x:x + w]
        return 'rel2020', pq_to_rel(a)
    if p.lower().endswith('.png'):  # web.py output: 10-bit PQ codes in a 16-bit PNG
        import imagecodecs
        a = imagecodecs.png_decode(pathlib.Path(p).read_bytes())[y:y + h, x:x + w]
        return 'rel2020', pq_to_rel(a)
    import tifffile
    mm = tifffile.memmap(p)
    a = np.asarray(mm[y:y + h, x:x + w])
    if a.dtype == np.float32:
        return 'rel2020', (a @ M709_TO_2020.T)
    return 'srgb16', a.astype(np.float32) / 65535.0


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def show(kind, a, transform):
    t = transform.split('z')[0]
    gain = {'T1': 1.0, 'T2': 16.0, 'T3': 0.25}[t]
    if kind == 'srgb16':
        return np.clip(a, 0, 1)
    x = (a * gain) @ M2020_TO_709.T
    x = np.where(x <= 0.8, x, 0.8 + 0.2 * (1 - np.exp(-(x - 0.8) / 0.8)))
    return srgb(x)


def main():
    out, transform = sys.argv[1], sys.argv[2]
    x, y, w, h = (int(v) for v in sys.argv[3:7])
    imgs = sys.argv[7:]
    zoom = int(transform.split('z')[1]) if 'z' in transform else 1
    parts = []
    for p in imgs:
        kind, a = read_region(p, x, y, w, h)
        d = (show(kind, a, transform) * 255 + 0.5).astype(np.uint8)
        if zoom > 1:
            d = d.repeat(zoom, 0).repeat(zoom, 1)
        parts.append(d)
        parts.append(np.full((d.shape[0], 4, 3), 255, np.uint8))
    from PIL import Image
    Image.fromarray(np.concatenate(parts[:-1], axis=1)).save(out)
    print(out, transform, 'origin', x, y, 'size', w, h, 'images', imgs)


if __name__ == '__main__':
    main()
