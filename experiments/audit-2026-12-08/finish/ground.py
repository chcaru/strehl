"""Is the ground pure black? (owner requirement) Desktop view vs the engine photograph.

python ground.py <out.json> <label>=<dump-dir>[,<result.tiff>] ...
Ground: pixels at least 48 px from anything brighter than code 26 (0.1) in the developed
view, whose 31 px mean is below code 8. Reports the share of ground pixels whose largest
channel is exactly 0, codes 1-2, and 3 or more, for the desktop's 8-bit view and for the
engine photograph (result.tiff, 16-bit, rounded to 8 bit) where given.
Control: the measure must read 100 % zero on an all-zero image and must count a planted
code-1 square.
"""
import sys, json, pathlib
import numpy as np
import tifffile
from scipy import ndimage as ndi

def census(codes, ground):
    g = codes[ground]
    return {'px': int(g.size), 'zero': float(np.mean(g == 0)), 'code1_2': float(np.mean((g >= 1) & (g <= 2))),
            'ge3': float(np.mean(g >= 3)), 'p999': float(np.percentile(g, 99.9)) if g.size else None}

z = np.zeros((300, 300), np.uint8); gm = np.ones_like(z, bool)
z2 = z.copy(); z2[100:130, 100:130] = 1
ctrl = {'all_zero': census(z, gm), 'planted_code1_900px': census(z2, gm)}
assert ctrl['all_zero']['zero'] == 1.0 and abs(ctrl['planted_code1_900px']['code1_2'] - 0.01) < 1e-9
out = {'controls': ctrl}
for spec in sys.argv[2:]:
    label, rest = spec.split('=', 1)
    parts = rest.split(',')
    d = pathlib.Path(parts[0])
    meta = json.loads((d / 'meta.json').read_text())
    W, H = meta['width'], meta['height']
    d8 = np.memmap(d / 'disp8.u8', dtype=np.uint8, mode='r').reshape(H, W, 3)
    mx = np.asarray(d8).max(-1)
    bright = ndi.maximum_filter(mx[::4, ::4], 25) > 26  # 4x decimated: ~100 px reach
    far = ~ndi.binary_dilation(mx[::4, ::4] > 26, iterations=12)
    dark = ndi.uniform_filter(mx[::4, ::4].astype(np.float32), 8) < 8
    ground = np.kron(far & dark, np.ones((4, 4), bool))[:H, :W]
    rec = {'ground_frac': float(ground.mean()), 'desktop_8bit': census(mx, ground)}
    if len(parts) > 1:
        r = tifffile.imread(parts[1])
        r8 = ((r.astype(np.uint32) * 255 + 32767) // 65535).astype(np.uint8).max(-1) if r.dtype == np.uint16 else r.max(-1)
        rec['engine_photograph_8bit'] = census(r8, ground)
    out[label] = rec
    print(label, json.dumps(rec), flush=True)
pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
