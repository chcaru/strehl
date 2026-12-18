"""qh-code-03 placebo: separate the order (develop then reduce, against reduce then develop) from the filter
(the view's 4 x 4 box, against the export's Mitchell).

    python -I view_placebo.py <full buffer dir> <view buffer dir> <prefix>

Arms at 2376 x 1584 (stride 4 of a 9504 x 6336 master):
- view: the desktop's view (box of scene-linear light, then develop): the order the lane calls wrong;
- export-box: the export's order (develop every pixel, then reduce in display-linear light) with the view's
  box: the order alone changed;
- export: the export (develop, then Mitchell): order and filter changed.
view against export-box is the order's effect; export-box against export is the filter's.
"""
import pathlib
import sys

import numpy as np

full, vdir, prefix = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
M2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
Y709 = np.array([0.2126, 0.7152, 0.0722])


def load(d, name):
    f = next(d.glob(name + '-*.f32'))
    w, h = map(int, f.stem.split('-')[-1].split('x'))
    return np.memmap(f, '<f4', mode='r', shape=(h, w, 3)), (w, h)


def dec(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def box4(a, f):
    h, w, _ = a.shape
    out = np.zeros((h // 4, w // 4, 3))
    for y0 in range(0, h, 512):
        blk = f(np.asarray(a[y0:y0 + 512], np.float64))
        out[y0 // 4:(y0 + blk.shape[0]) // 4] = blk.reshape(blk.shape[0] // 4, 4, w // 4, 4, 3).mean((1, 3))
    return out


fs, (W, H) = load(full, 'full-sdr')
fh, _ = load(full, 'full-hdr')
sdr_box = box4(fs, dec)                               # display-linear sRGB
hdr_box = box4(fh, lambda v: (v / 203.0) @ M2020_TO_709.T)
esdr, (w, h) = load(vdir, 'export-sdr')
ehdr, _ = load(vdir, 'export-hdr')
vhdr, _ = load(vdir, 'view-hdr')
vsdr = np.fromfile(next(vdir.glob('view-sdr-*.u8')), np.uint8).reshape(h, w, 3) / 255.0
assert sdr_box.shape == (h, w, 3), (sdr_box.shape, h, w)
y = {
    'SDR view': dec(vsdr) @ Y709,
    'SDR export-box': sdr_box @ Y709,
    'SDR export': dec(np.asarray(esdr, np.float64)) @ Y709,
    'HDR view': np.asarray(vhdr, np.float64) @ Y709,
    'HDR export-box': hdr_box @ Y709,
    'HDR export': ((np.asarray(ehdr, np.float64) / 203.0) @ M2020_TO_709.T) @ Y709,
}
print(f'{prefix}: {w}x{h}')
for dom, th in (('SDR', (0.8,)), ('HDR', (0.8, 1.0, 2.0))):
    for arm in ('view', 'export-box', 'export'):
        v = y[f'{dom} {arm}']
        over = '  '.join(f'over {t}: {100 * np.mean(v > t):.3f} %' for t in th)
        print(f'  {dom} {arm:10}: mean {v.mean():.4f}  {over}  p99.9 {np.percentile(v, 99.9):.3f}  p99.99 {np.percentile(v, 99.99):.3f}')
    a, b, c = y[f'{dom} view'], y[f'{dom} export-box'], y[f'{dom} export']
    print(f'  {dom} order alone (view / export-box): mean x{a.mean() / b.mean():.3f}; filter alone (export-box / export): '
          f'mean x{b.mean() / c.mean():.3f}')
