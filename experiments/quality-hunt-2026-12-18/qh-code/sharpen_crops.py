"""qh-code-01 crops: the buffers `qh_code_web_preset_sharpening_on_a_master_crop` writes (QH_OUT), as PNGs.

    python -I sharpen_crops.py <QH_OUT dir> <prefix> <out dir>

One display transform for every panel: HDR light in nits / 203 (reference white -> 1.0), Rec.2020 to linear
sRGB, clipped to 0..1, sRGB-coded, 8 bit. SDR panels are the export's own sRGB codes. Also the sharpening's
effect on luminance (ln Y sharp - ln Y plain), x10, mid-grey = 0, for SDR, HDR today and the prototype.
"""
import pathlib
import sys

import imagecodecs
import numpy as np

src, prefix, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
M2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])


def load(name):
    f = next(src.glob(name + '-*.f32'))
    w, h = map(int, f.stem.split('-')[-1].split('x'))
    return np.fromfile(f, '<f4').reshape(h, w, 3)


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def dec(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hdr_view(v):
    return (enc((v / 203.0) @ M2020_TO_709.T) * 255 + 0.5).astype(np.uint8)


def y709(v):
    return v @ np.array([0.2126, 0.7152, 0.0722])


def y2020(v):
    return v @ np.array([0.2627, 0.6780, 0.0593])


panels = {}
for k in ('hdr-plain', 'hdr-sharp', 'hdr-proto'):
    panels[k] = load(k)
    imagecodecs.imwrite(out / f'{prefix}-{k}.png', hdr_view(panels[k]))
for k in ('sdr-plain', 'sdr-sharp'):
    panels[k] = load(k)
    imagecodecs.imwrite(out / f'{prefix}-{k}.png', (np.clip(panels[k], 0, 1) * 255 + 0.5).astype(np.uint8))


def effect(a, b, y):
    d = np.log(np.maximum(y(b), 1e-6)) - np.log(np.maximum(y(a), 1e-6))
    return (np.clip(0.5 + 5 * d, 0, 1) * 255 + 0.5).astype(np.uint8)


imagecodecs.imwrite(out / f'{prefix}-effect-sdr.png',
                    effect(dec(panels['sdr-plain']), dec(panels['sdr-sharp']), y709))
imagecodecs.imwrite(out / f'{prefix}-effect-hdr-today.png', effect(panels['hdr-plain'], panels['hdr-sharp'], y2020))
imagecodecs.imwrite(out / f'{prefix}-effect-hdr-proto.png', effect(panels['hdr-plain'], panels['hdr-proto'], y2020))
print('written to', out)
