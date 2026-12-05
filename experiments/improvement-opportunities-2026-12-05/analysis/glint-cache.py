"""Cache one member of every highlight (short-exposure) group of a capture as a raw mosaic cube,
and register consecutive frames to each other.

  python glint-cache.py <capture folder> <index.json from stack-index.py> <out folder> [member] [tier]

Writes <out>/cube.u16 (frames x H x W, uint16 raw values, memory-mapped), <out>/meta.json (focus
positions, names, black levels, CFA pattern, and for each consecutive pair the similarity that
carries a point of frame i to frame i+1: shift, scale about the frame centre, rotation, with the
tile residual). Restored ARWs are deleted as soon as they are read. Registration is the tile
phase-correlation of twin-register.py (planted-transform control there).
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
import rawpy
from scipy import ndimage

import raws

spec = importlib.util.spec_from_file_location('twin', pathlib.Path(__file__).with_name('twin-register.py'))
twin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(twin)

src = pathlib.Path(sys.argv[1])
rows = json.loads(pathlib.Path(sys.argv[2]).read_text())
out = pathlib.Path(sys.argv[3])
member = int(sys.argv[4]) if len(sys.argv) > 4 else 1
tier = sys.argv[5] if len(sys.argv) > 5 else 'highlight'
out.mkdir(parents=True, exist_ok=True)
sel = sorted((r for r in rows if r['tier'] == tier and r['member'] == member), key=lambda r: (r['focus'], r['unix_ms']))
# keep the last take of a plane (retakes supersede)
by_plane = {}
for r in sel:
    by_plane[r['plane']] = r
sel = sorted(by_plane.values(), key=lambda r: r['focus'])

cube = None
meta = {'frames': [], 'pairs': []}
prev = None
k = np.array([1, 2, 1], np.float32) / 4
for i, r in enumerate(sel):
    arw = raws.restore(src / (r['name'] + '.straw'), out / 'tmp')
    with rawpy.imread(str(arw)) as raw:
        img = raw.raw_image_visible.copy()
        black = [float(b) for b in raw.black_level_per_channel]
        pattern = raw.raw_pattern.copy().tolist()
        colours = raw.color_desc.decode()
    arw.unlink()
    if cube is None:
        cube = np.lib.format.open_memmap(out / 'cube.npy', mode='w+', dtype=np.uint16, shape=(len(sel),) + img.shape)
        meta.update({'black': black, 'pattern': pattern, 'colours': colours, 'shape': list(img.shape)})
    cube[i] = img
    lum = img.astype(np.float32) - black[0]
    lum = ndimage.convolve1d(ndimage.convolve1d(lum, k, axis=0, mode='nearest'), k, axis=1, mode='nearest')
    meta['frames'].append({'name': r['name'], 'focus': r['focus'], 'plane': r['plane'], 'unix_ms': r['unix_ms'],
                           'shutter': r['shutter']})
    if prev is not None:
        tiles = twin.pick_tiles(prev, 120)
        d = twin.measure(prev, lum, tiles)
        pts = np.array([(y + twin.T / 2, x + twin.T / 2) for y, x in tiles])
        fit, res = twin.fit_similarity(pts, d, lum.shape)
        fit['tiles'] = len(tiles)
        meta['pairs'].append(fit)
        print(i, r['focus'], {q: round(float(v), 3) for q, v in fit.items()}, flush=True)
    prev = lum
    (out / 'meta.json').write_text(json.dumps(meta))
cube.flush()
print('frames', len(sel))
