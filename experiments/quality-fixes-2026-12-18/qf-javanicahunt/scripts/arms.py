"""One place in several finished pictures, side by side, crops only (memory-mapped, not heavy).

    python arms.py <out.png> <gain> <zoom> <size> <x,y> [<x,y> ...]
Columns: export | master | master without the 0.6 s groups | master of the final glint fix | plane index of the depth map (black = first, white = last).
The masters are linear and camera-neutral; one factor, fitted on the whole crop's median light, brings them to the export's level,
so only the look is compared, not the level.
"""
import pathlib
import sys

import numpy as np
import tifffile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

F = pathlib.Path('C:/strehl-scratch/impl/qf-javanicafinish/runs')
E = np.load(V.W / 'work' / 'hdr.npy', mmap_mode='r')
P = tifffile.memmap(F / 'p1' / 'master.tiff', mode='r')
N = tifffile.memmap(F / 'p1-nohl' / 'master.tiff', mode='r')
X = tifffile.memmap('C:/strehl-scratch/impl/qf-glintsquares/flakes/runs/g4-rank/master.tiff', mode='r')
D = tifffile.imread(F / 'p1' / 'result.depth.tif', key=0).astype(np.float32)

if __name__ == '__main__':
    out, g, z, s = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    rows = []
    for p in sys.argv[5:]:
        x, y = (int(v) for v in p.split(','))
        x, y = min(max(x - s // 2, 0), 9504 - s), min(max(y - s // 2, 0), 6336 - s)
        e = np.asarray(E[y:y + s, x:x + s])
        row = [e]
        for m in (P, N, X):
            c = np.asarray(m[y:y + s, x:x + s], np.float32)[..., :3]
            row.append(c * np.median(e @ V.LUM) / max(np.median(c @ V.LUM), 1e-9))
        d = D[np.minimum(np.arange(y, y + s) // 16, D.shape[0] - 1)][:, np.minimum(np.arange(x, x + s) // 16, D.shape[1] - 1)]
        print('x', x, 'y', y, 'median nits %.3f' % np.median(e @ V.LUM), 'planes %d to %d, middle %d' % (d.min(), d.max(), np.median(d)))
        im = [V.show(q, g) for q in row] + [np.repeat((np.clip(d / 106, 0, 1) * 255).astype(np.uint8)[..., None], 3, 2)]
        im = [np.repeat(np.repeat(q, z, 0), z, 1) for q in im]
        rows.append(np.hstack([v for q in im for v in (q, np.full((s * z, 4, 3), 90, np.uint8))][:-1]))
        rows.append(np.full((4, rows[-1].shape[1], 3), 90, np.uint8))
    V.save(np.vstack(rows[:-1]), out)
