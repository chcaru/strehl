"""Review of audit row 8 (8-bit banding): is the row-run tread metric direction-biased?

  python banding_check.py controls
  python banding_check.py <owner master folder> [...]

The finish lane's banding.py measures runs of one 8-bit code along ROWS (every 8th row) inside a
smooth mask. A contour tread's width is perpendicular to the contour; a run along a row is
width / |cos(theta)| for a gradient at angle theta from x, and unbounded for a vertical gradient. Arms:
  rows   banding.py's treads() as written (imported, unchanged), rows
  cols   the same on the transposed image (runs down columns)
  grad   tread width from the smoothed gradient: 1 / |grad| (code / px); share of smooth pixels whose
         tread would be >= 8 px. Independent of direction; blind to noise breaking treads (the mask
         already requires < 0.5 code rms of fine noise, so noise cannot break them there).
Image: the owner master's green through the desktop's baseline alone (place, shoulder if any, sRGB,
S-curve; no recipe), in 8-bit code units; mask as banding.py (gradient of the 3 px Gaussian < 0.5
code / px, fine-noise rms < 0.5 code, level > 2 codes).
Controls: x ramp, y ramp and 45-degree ramp of 1 code / 10 px; all three must read 10 px treads.
"""
import json
import pathlib
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

# banding.py runs on import, so its treads() is taken from the file's source unchanged (ast) and exec'd.
import ast  # noqa: E402
_src = (pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08' / 'finish' / 'banding.py').read_text()
_fn = next(n for n in ast.parse(_src).body if isinstance(n, ast.FunctionDef) and n.name == 'treads')
exec(compile(ast.Module([_fn], []), 'banding.py', 'exec'), globals())


def grad_share(g, mask):
    sm = ndi.gaussian_filter(g, 3)
    gr = np.hypot(*np.gradient(sm))
    w = 1.0 / np.maximum(gr[mask], 1e-6)
    return {'frac_px_tread_ge8': float((w >= 8).mean()) if w.size else 0.0,
            'median_tread_px': float(np.median(w)) if w.size else 0.0}


def controls():
    out = {}
    yy, xx = np.mgrid[0:600, 0:600].astype(np.float64)
    for name, f in (('x', xx / 10), ('y', yy / 10), ('45', (xx + yy) / np.sqrt(2) / 10)):
        c = np.round(f + 20)
        m = np.ones_like(c, bool)
        out[name] = {'rows': treads(c, m, 1)['mean'], 'cols': treads(c.T, m.T, 1)['mean'],
                     'grad_median': grad_share(f + 20, m)['median_tread_px']}
    return out


def baseline(path):
    d = tifffile.TiffFile(path).pages[0].description
    return json.loads(re.search(r'DisplayBaseline: (\{.*?\})', d).group(1))


def display_green(v, b):
    l = np.maximum(0.2126 * v[..., 0] + 0.7152 * v[..., 1] + 0.0722 * v[..., 2], 0)
    s = 1 / (b['white'] - b['black'])
    y = (l - b['black']) * s
    soft = 0.5 * (y + np.sqrt(y * y + 1.6e-5))
    gain = np.where(l > 0, np.minimum(soft / np.where(l > 0, l, 1), s), 0) * b['exposure_gain']
    p = v * gain[..., None]
    if b.get('shoulder'):
        k = b['shoulder']
        m = p.max(axis=-1)
        rolled = k + (1 - k) * (1 - np.exp(-(m - k) / (1 - k)))
        p = np.where((m > k)[..., None], p * (rolled / np.maximum(m, 1e-9))[..., None], p)
    x = np.clip(p[..., 1], 0, 1)
    x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
    x = x + (x * x * (3 - 2 * x) - x) * b['contrast']
    return x * 255


if __name__ == '__main__':
    if sys.argv[1] == 'controls':
        print(json.dumps(controls(), indent=1))
        sys.exit()
    out = {'controls': controls()}
    for folder in map(pathlib.Path, sys.argv[1:]):
        b = baseline(folder / 'master.tiff')
        m = tifffile.memmap(folder / 'master.tiff')
        H = m.shape[0]
        acc = {'rows': [], 'cols': [], 'grad': []}
        npx = 0
        for y0 in range(0, H - 512 + 1, 512):
            g = display_green(np.asarray(m[y0:y0 + 512], np.float64), b)
            sm = ndi.gaussian_filter(g, 3)
            grad = np.hypot(*np.gradient(sm))
            noise = np.sqrt(ndi.uniform_filter((g - ndi.gaussian_filter(g, 1.5)) ** 2, 15))
            mask = (grad < 0.5) & (noise < 0.5) & (sm > 2.0)
            npx += int(mask.sum())
            c8 = np.floor(g + 0.5)
            acc['rows'].append(treads(c8, mask))
            acc['cols'].append(treads(c8.T, mask.T))
            gs = grad_share(g, mask)
            acc['grad'].append((gs['frac_px_tread_ge8'], int(mask.sum())))
        res = {'smooth_frac': npx / (m.shape[0] * m.shape[1])}
        for k in ('rows', 'cols'):
            rows = acc[k]
            n = sum(r['n'] for r in rows)
            # banding.py's own aggregation (weights per-strip pixel fractions by run count)
            res[k + '_frac_ge8_as_banding_py'] = sum(r['frac_px_in_ge8'] * r['n'] for r in rows) / max(n, 1)
            res[k + '_tread_mean'] = sum(r['mean'] * r['n'] for r in rows) / max(n, 1)
        tot = sum(c for _, c in acc['grad'])
        res['grad_frac_ge8'] = sum(f * c for f, c in acc['grad']) / max(tot, 1)
        out[folder.name] = res
        print(folder.name, json.dumps(res), flush=True)
    pathlib.Path(__file__).with_name('results').mkdir(exist_ok=True)
    json.dump(out, open(pathlib.Path(__file__).with_name('results') / 'banding-check.json', 'w'), indent=1)
