"""Census lane, part 2: a registered crop stack for the occlusion study.

  python extract.py <tag> <stack> <x> <y> <size> <first plane> <last plane> <name>

Every plane in the range (0-based map index) from the RAWs, on the master's lattice over the box
(frames.Placer: nominal four-shot assembly, the render's own in-focus map and coverage, cubic B-spline; no
per-plane refinement, so in-focus content lands within about 0.15 px rms of the master, measured in
census.md). Writes C:/strehl-scratch/frontier/census/stacks/<name>.npz: planes, rgb (n, size, size, 3) camera
RGB in DN, clip (n, size, size), master (size, size, 3) linear, depth (size, size) (the depth map's focus page,
bilinear to pixels), contrast (the depth map's second page, nearest), colour (3x3 camera -> master by least
squares on a per-pixel nearest-plane composite), white (the master's tone white), wb.
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import frames  # noqa: E402
import look  # noqa: E402

tag, stack = sys.argv[1], sys.argv[2]
x, y, size, p0, p1 = (int(v) for v in sys.argv[3:8])
name = sys.argv[8]
P = frames.Placer(tag, stack)
m = tifffile.memmap(str(frames.SCR / 'out' / tag / 'master.tiff'), mode='r')
mc = np.asarray(m[y:y + size, x:x + size, :3], np.float32)
d = tifffile.imread(str(frames.SCR / 'out' / tag / 'result.depth.tif'))
yy, xx = np.meshgrid((np.arange(y, y + size) + 0.5) / 16 - 0.5, (np.arange(x, x + size) + 0.5) / 16 - 0.5, indexing='ij')
depth = ndi.map_coordinates(d[0], [yy, xx], order=1, mode='nearest').astype(np.float32)
contrast = ndi.map_coordinates(d[1], [yy, xx], order=0, mode='nearest').astype(np.float32)
planes = [p for p in range(p0, p1 + 1) if p in P.maps and (p + 1) in P.groups]
rgb = np.zeros((len(planes), size, size, 3), np.float32)
clip = np.zeros((len(planes), size, size), bool)
wb = None
for i, p in enumerate(planes):
    rgb[i], clip[i], wb = P.plane_crop(p, x, y, size, size)
    print('plane', p, 'mean DN', np.round(rgb[i].mean(axis=(0, 1)), 1), 'clipped', round(float(clip[i].mean()), 5), flush=True)
near = np.clip(np.rint(depth).astype(int), planes[0], planes[-1]) - planes[0]
sel = np.take_along_axis(rgb, near[None, :, :, None], axis=0)[0]
ok = ~np.take_along_axis(clip, near[None], axis=0)[0]
M = frames.fit_colour(sel[ok], mc[ok])
white, _ = look.master_white(tag)
out = frames.SCR / 'stacks'
out.mkdir(parents=True, exist_ok=True)
np.savez(out / (name + '.npz'), planes=np.array(planes), rgb=rgb, clip=clip, master=mc, depth=depth, contrast=contrast,
         colour=M, white=np.float32(white or 1.0), wb=wb, box=np.array([x, y, size]))
err = (sel @ M.T - mc)[ok]
print('saved', out / (name + '.npz'), 'colour fit rms residual / master rms: %.3f' % (np.sqrt((err ** 2).mean()) / np.sqrt((mc[ok] ** 2).mean())))
