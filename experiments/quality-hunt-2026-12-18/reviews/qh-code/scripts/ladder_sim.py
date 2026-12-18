"""qh-code-04 picture evidence: one extra Catmull-Rom resample on the sites a ladder rung would replace.

    python -I ladder_sim.py <master> <x> <y> <size> <fx> <fy> <gx> <gy> <out dir> <prefix>

Reads a native crop of the master (read only). The sites a shorter rung replaces are those whose
5 x 5 window (GUARD 2, `highlight-fusion.rs:1478`) reaches the companion's ramp: the master's green at or
over 0.75 x the companion ratio (24.9 on the moth, so 18.7 master units), grown by 2. Two arms with the
same net displacement f + g: `composed` (the lane's fix) pulls every site once, Catmull-Rom at f + g;
`today` pulls the replaced sites (grown by 2 more: the second pull's footprint) twice, at the rung's
fraction f and then the gather's fraction g, and every other site once at f + g. Control: f = 0 must give
identical arms. Writes both arms as TIFF crops with the master's description, for
`strehl-cli develop --hdr` with the owner's recipe.
"""
import sys

import numpy as np
import tifffile
from scipy.ndimage import binary_dilation

master, x, y, s = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
fx, fy = float(sys.argv[5]), float(sys.argv[6])
gx, gy = float(sys.argv[7]), float(sys.argv[8])
out, prefix = sys.argv[9], sys.argv[10]
ONSET = 0.75 * 24.9

t = tifffile.TiffFile(master)
desc = t.pages[0].description
m = tifffile.memmap(master, mode='r')
pad = 16
a = np.ascontiguousarray(m[y - pad:y + s + pad, x - pad:x + s + pad]).astype(np.float64)


def cr(f):
    return np.array([-0.5 * f ** 3 + f ** 2 - 0.5 * f, 1.5 * f ** 3 - 2.5 * f ** 2 + 1,
                     -1.5 * f ** 3 + 2 * f ** 2 + 0.5 * f, 0.5 * f ** 3 - 0.5 * f ** 2])


def cr_axis(img, f, axis):
    """Value at position i + f along `axis` (taps i-1 .. i+2), edge clamped."""
    w = cr(f)
    n = img.shape[axis]
    out = np.zeros_like(img)
    for k, wk in enumerate(w):
        idx = np.clip(np.arange(n) + k - 1, 0, n - 1)
        out += wk * np.take(img, idx, axis=axis)
    return out


def pull(img, f, g):
    """Catmull-Rom at f then at g on both axes (f = (fx, fy)); g None: once at f."""
    e = cr_axis(cr_axis(img, f[1], 0), f[0], 1)
    if g is not None:
        e = cr_axis(cr_axis(e, g[1], 0), g[0], 1)
    return e


assert fx + gx < 1 and fy + gy < 1
core = a[..., 1] >= ONSET
replaced = binary_dilation(core, np.ones((5, 5), bool))
touched = binary_dilation(replaced, np.ones((5, 5), bool))
comp = pull(a, (fx + gx, fy + gy), None)
twice = pull(a, (fx, fy), (gx, gy))
today = comp.copy()
today[touched] = twice[touched]
# Control: f = 0, the two arms are the same.
z = pull(a, (gx, gy), None)
z2 = pull(a, (0.0, 0.0), (gx, gy))
print(f'control f = 0: max |difference| {np.abs(z - z2).max():.2e}')
inner = (slice(pad, pad + s), slice(pad, pad + s))
a, b, core, replaced, touched = comp[inner], today[inner], core[inner], replaced[inner], touched[inner]
print(f'crop ({x}, {y}) {s} px, fraction ({fx}, {fy}): core sites {core.sum()}, replaced sites {replaced.sum()}, '
      f'touched {touched.sum()} ({100 * touched.mean():.2f} % of the crop)')
lum = lambda v: v @ np.array([0.2126, 0.7152, 0.0722])
la, lb = lum(a), lum(b)
for lo, hi, name in ((0, 1.786, 'under display white'), (1.786, 8.8, 'white to the HDR peak'),
                     (8.8, 1e9, 'over the HDR peak')):
    sel = touched & (la >= lo) & (la < hi)
    if sel.sum():
        r = np.abs(lb[sel] / np.maximum(la[sel], 1e-6) - 1)
        print(f'  touched {name:22}: {sel.sum():6d} px, |relative change| median {np.median(r):.4f} '
              f'p95 {np.percentile(r, 95):.4f} max {r.max():.4f}')
for arm, v in (('composed', a), ('today', b)):
    tifffile.imwrite(f'{out}/{prefix}-{arm}.tiff', v.astype(np.float32), description=desc, photometric='rgb', metadata=None)
np.save(f'{out}/{prefix}-touched.npy', touched)
print('written', out)
