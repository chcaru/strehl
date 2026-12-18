"""Review of qh-code-03: the desktop view against the export at the same size (`qhr_view_against_export`).

    python -I view_review.py <buffer dir> <out dir> <prefix> [x,y,s ...]

SDR: the view's 8-bit codes against the export's SDR base (sRGB codes), as the lane measured.
HDR: the view's linear texture (developed_sample of the box mean, linear sRGB, 1.0 = reference white)
against the export's HDR rendition (Rec.2020 nits / 203, to linear sRGB). The HDR export is the owner's
Web file's rendition, so this is the comparison that says what the Web file holds.
Crops: SDR panels are their own sRGB codes; HDR panels share one transform: linear sRGB / 4 (two stops
down, so light up to four times reference white stays unclipped), clipped, sRGB-coded.
"""
import pathlib
import sys

import imagecodecs
import numpy as np

src, out, prefix = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
wins = [tuple(map(int, w.split(','))) for w in sys.argv[4:]]
out.mkdir(parents=True, exist_ok=True)
M2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
Y709 = np.array([0.2126, 0.7152, 0.0722])


def load(name):
    f = next(src.glob(name + '-*.f32'))
    w, h = map(int, f.stem.split('-')[-1].split('x'))
    return np.fromfile(f, '<f4').reshape(h, w, 3).astype(np.float64), (w, h)


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def dec(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


esdr, (w, h) = load('export-sdr')
vhdr, _ = load('view-hdr')
ehdr, _ = load('export-hdr')
ehdr = (ehdr / 203.0) @ M2020_TO_709.T
vsdr = np.fromfile(next(src.glob('view-sdr-*.u8')), np.uint8).reshape(h, w, 3).astype(np.float64) / 255
ys = {'view SDR': dec(vsdr) @ Y709, 'export SDR': dec(esdr) @ Y709, 'view HDR': vhdr @ Y709,
      'export HDR': ehdr @ Y709}
print(f'{prefix}: {w}x{h}')
print('  SDR: mean display luminance view {:.4f} export {:.4f} (x{:.3f}); over 0.8: view {:.3f} % export {:.3f} %'.format(
    ys['view SDR'].mean(), ys['export SDR'].mean(), ys['view SDR'].mean() / ys['export SDR'].mean(),
    100 * (ys['view SDR'] > 0.8).mean(), 100 * (ys['export SDR'] > 0.8).mean()))
print('       rms difference {:.2f} 8-bit codes'.format(np.sqrt(np.mean(((vsdr - esdr) * 255) ** 2))))
v, e = ys['view HDR'], ys['export HDR']
print('  HDR: mean luminance (x white) view {:.4f} export {:.4f} (x{:.3f})'.format(v.mean(), e.mean(), v.mean() / e.mean()))
for t in (0.8, 1.0, 2.0, 4.0):
    print(f'       over {t} x white: view {100 * (v > t).mean():.3f} %  export {100 * (e > t).mean():.3f} %')
for p in (99, 99.9, 99.99):
    print(f'       p{p} luminance: view {np.percentile(v, p):.3f}  export {np.percentile(e, p):.3f}')
# Below white only (where the HDR rendition is meant to equal the SDR style).
m = (e > 1 / 256) & (e < 0.6)
r = np.log(np.maximum(v[m], 1e-6) / np.maximum(e[m], 1e-6))
print(f'  HDR below 0.6 of white: median ln(view / export) {np.median(r):+.4f}, rms {np.sqrt(np.mean(r ** 2)):.4f}')

for (x, y, s) in wins:
    sl = (slice(y, y + s), slice(x, x + s))
    gut = np.zeros((s, 4, 3), np.uint8)
    a = (np.clip(vsdr[sl], 0, 1) * 255 + 0.5).astype(np.uint8)
    b = (np.clip(esdr[sl], 0, 1) * 255 + 0.5).astype(np.uint8)
    imagecodecs.imwrite(out / f'{prefix}-x{x}-y{y}-s{s}-sdr-view-vs-export.png', np.concatenate([a, gut, b], 1))
    a = (enc(vhdr[sl] / 4) * 255 + 0.5).astype(np.uint8)
    b = (enc(ehdr[sl] / 4) * 255 + 0.5).astype(np.uint8)
    imagecodecs.imwrite(out / f'{prefix}-x{x}-y{y}-s{s}-hdr-view-vs-export.png', np.concatenate([a, gut, b], 1))
    print(f'  window ({x}, {y}) {s}: SDR mean view/export {ys["view SDR"][sl].mean() / ys["export SDR"][sl].mean():.3f}'
          f', over 0.8 view {100 * (ys["view SDR"][sl] > 0.8).mean():.2f} % export {100 * (ys["export SDR"][sl] > 0.8).mean():.2f} %'
          f'; HDR mean view/export {v[sl].mean() / e[sl].mean():.3f}, over 1 x white view {100 * (v[sl] > 1).mean():.2f} %'
          f' export {100 * (e[sl] > 1).mean():.2f} %')
