"""Census lane: the master beside single focal planes at one spot, one display transform.

  python planeview.py <tag> <stack> <x> <y> [size=200] [zoom=2] [planes=auto|i,j,...] [white=1] [gain=1] [name=]

Strip, left to right: the linear master, then each plane (from the RAWs, placed on the master's lattice by
frames.Placer, residual translation removed, camera RGB mapped to the master's colour by a 3x3 least-squares fit
on this crop). All through (value / (white x tone white)) x gain -> sRGB curve -> 8 bit; nearest-neighbour zoom.
planes=auto takes the 10th, 50th and 90th percentile of the depth map over the crop (rounded).
Prints each plane's residual shift and the depth percentiles.
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import frames  # noqa: E402
import look  # noqa: E402

pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag, stack, x, y = pos[0], pos[1], int(pos[2]), int(pos[3])
size, zoom = int(kv.get('size', 200)), int(kv.get('zoom', 2))
wscale, gain = float(kv.get('white', 1)), float(kv.get('gain', 1))
P = frames.Placer(tag, stack)
m = tifffile.memmap(str(frames.SCR / 'out' / tag / 'master.tiff'), mode='r')
white, _ = look.master_white(tag)
d = tifffile.imread(str(frames.SCR / 'out' / tag / 'result.depth.tif'))
f = d[0, y // 16:(y + size + 15) // 16, x // 16:(x + size + 15) // 16]
pct = np.percentile(f, [10, 50, 90])
if kv.get('planes', 'auto') == 'auto':
    planes = sorted(set(int(round(v)) for v in pct))
else:
    planes = [int(v) for v in kv['planes'].split(',')]
pad = 28
X0, Y0, S = max(0, x - pad), max(0, y - pad), size + 2 * pad
mc = np.asarray(m[Y0:Y0 + S, X0:X0 + S, :3], np.float32)


def disp(a):
    return (look.srgb(a / (white * wscale) * gain) * 255 + 0.5).astype(np.uint8)


tiles = [disp(mc[y - Y0:y - Y0 + size, x - X0:x - X0 + size])]
print('depth 10/50/90 %:', np.round(pct, 1), 'planes', planes)
for idx in planes:
    rgb, cl, wb = P.plane_crop(idx, X0, Y0, S, S)
    dy, dx = frames.phase_shift(mc[..., 1], rgb[..., 1])
    if abs(dy) < 3 and abs(dx) < 3:
        rgb, cl, wb = P.plane_crop(idx, X0, Y0, S, S, shift=(-dx, -dy))
    M = frames.fit_colour(rgb[~cl], mc[~cl])
    out = rgb @ M.T
    print('plane', idx, 'residual dy dx %.2f %.2f' % (dy, dx), 'clipped share %.4f' % cl.mean())
    tiles.append(disp(out[y - Y0:y - Y0 + size, x - X0:x - X0 + size]))
gap = np.full((size, 3, 3), 255, np.uint8)
row = []
for t in tiles:
    row += [t, gap]
strip = np.concatenate(row[:-1], axis=1)
if zoom != 1:
    strip = np.repeat(np.repeat(strip, zoom, axis=0), zoom, axis=1)
name = kv.get('name') or '%s-master-vs-planes-%s-x%d-y%d-s%d-x%dview%s.png' % (
    tag, '-'.join(str(p) for p in planes), x, y, size, zoom, ('-gain%g' % gain if gain != 1 else '') + ('-white%g' % wscale if wscale != 1 else ''))
Image.fromarray(strip).save(look.SH / name)
print(look.SH / name)
