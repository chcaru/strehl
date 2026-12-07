"""Through-focus crop cubes for the GS4 gate: one member of every plane, every tier and shutter,
cropped at fixed master regions and carried into each frame by the engine's own warp sidecar.

  python crop-cube.py <capture> <index.json> <warpmap.txt> <out dir> <regions.json> [member 1] [workers 8]

regions.json: [{"name": ..., "x": master x, "y": master y, "size": master px}, ...]. For each plane the
region's centre goes through the sidecar (glints/warpmap.py, reference -> frame; the remaining global
similarity is the same at every plane, so it is left out: all planes move together). The frame
window is cut at an even origin (CFA phase kept) with a 32 px margin; the fractional remainder of the
centre is kept so the consumer can resample every plane onto one grid.

Writes <out>/<region>.npz: cfa (planes, S+64, S+64) uint16 raw values, plane, focus, tier, shutter,
origin (y0, x0), centre (fy, fx), black, pattern. Restored ARWs are deleted as soon as read. The
capture is read only.
"""
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'night-2026-12-07' / 'glints'))
sys.path.insert(0, str(HERE.parents[2] / 'improvement-opportunities-2026-12-05' / 'analysis'))
import warpmap as wm  # noqa: E402

MARGIN = 32


def one(args):
    src, row, tmp, regions, warp_path = args
    import rawpy
    import raws
    warp = wm.load(warp_path)
    arw = raws.restore(pathlib.Path(src) / (row['name'] + '.straw'), pathlib.Path(tmp) / row['name'])
    with rawpy.imread(str(arw)) as raw:
        img = raw.raw_image_visible.copy()
        black = [float(b) for b in raw.black_level_per_channel]
        pattern = raw.raw_pattern.copy().tolist()
    arw.unlink()
    out = {}
    idx = row['plane'] - 1
    for r in regions:
        S = r['size']
        if idx not in warp[1]:
            out[r['name']] = None
            continue
        fy, fx = wm.sidecar_master_to_frame(r['y'] + S / 2, r['x'] + S / 2, warp, idx)
        y0 = int(np.floor(fy - S / 2)) - MARGIN
        x0 = int(np.floor(fx - S / 2)) - MARGIN
        y0 -= y0 % 2
        x0 -= x0 % 2
        n = S + 2 * MARGIN
        out[r['name']] = (img[y0:y0 + n, x0:x0 + n].copy(), (y0, x0), (fy, fx))
    return row, out, black, pattern


def main():
    src, index, warp_path, out = sys.argv[1], sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4])
    regions = json.loads(pathlib.Path(sys.argv[5]).read_text())
    member = int(sys.argv[6]) if len(sys.argv) > 6 else 1
    workers = int(sys.argv[7]) if len(sys.argv) > 7 else 8
    out.mkdir(parents=True, exist_ok=True)
    rows = [r for r in json.loads(pathlib.Path(index).read_text()) if r['member'] == member]
    last = {}
    for r in sorted(rows, key=lambda r: r['unix_ms']):
        last[(r['tier'], r['shutter'], r['plane'])] = r  # retakes supersede
    rows = sorted(last.values(), key=lambda r: (str(r['tier']), r['shutter'], r['plane']))
    tmp = out / 'tmp'
    acc = {r['name']: [] for r in regions}
    black = pattern = None
    with ProcessPoolExecutor(workers) as ex:
        for i, (row, crops, black, pattern) in enumerate(
                ex.map(one, [(src, r, str(tmp), regions, warp_path) for r in rows])):
            for name, v in crops.items():
                if v is not None:
                    acc[name].append((row, v))
            if i % 20 == 0:
                print(i, len(rows), row['tier'], row['shutter'], row['plane'], flush=True)
    for name, items in acc.items():
        np.savez(out / f'{name}.npz',
                 cfa=np.stack([v[0] for _, v in items]),
                 plane=np.array([r['plane'] for r, _ in items]),
                 focus=np.array([r['focus'] for r, _ in items], np.float64),
                 tier=np.array([str(r['tier']) for r, _ in items]),
                 shutter=np.array([r['shutter'] for r, _ in items]),
                 origin=np.array([v[1] for _, v in items]),
                 centre=np.array([v[2] for _, v in items]),
                 black=np.array(black), pattern=np.array(pattern))
        print(name, len(items), 'frames')


if __name__ == '__main__':
    main()
