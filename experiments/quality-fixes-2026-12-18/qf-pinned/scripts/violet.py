"""qf-pinned: find violet-in-white places in a linear master (BT.709 float TIFF) and, optionally, in a decoded
HDR export (.npy of PQ codes, Rec.2020).

    python -I violet.py master <master.tiff> <out.tsv> [lo]
    python -I violet.py export <codes.npy> <out.tsv> [lo_rel]
    python -I violet.py control

A pixel is "violet in white" when it is bright (its largest channel at least `lo`, master units, default 1.0 =
reference white of the master; for the export `lo_rel` of 203-nit white after Rec.2020 -> Rec.709, default 1.0)
and green is under 0.85 of both red and blue (the hunt's test, Q4). Components by 8-connectivity; each line:
size, centroid x y, bbox, median R G B. The control plants a violet blob inside a white plateau and a real
violet glint below the level, and must find the first only.
"""
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from rv import pq_to_rel, M2020_TO_709  # noqa: E402


def violet_mask(rgb, lo):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = np.maximum(np.maximum(r, g), b)
    return (m >= lo) & (g < 0.85 * r) & (g < 0.85 * b)


def components(mask, rgb, ox=0, oy=0):
    lab, n = ndi.label(mask, structure=np.ones((3, 3), bool))
    out = []
    if n == 0:
        return out
    objs = ndi.find_objects(lab)
    for i, sl in enumerate(objs, 1):
        sub = lab[sl] == i
        ys, xs = np.nonzero(sub)
        vals = rgb[sl][sub]
        med = np.median(vals, axis=0)
        out.append((int(sub.sum()), ox + sl[1].start + xs.mean(), oy + sl[0].start + ys.mean(),
                    ox + sl[1].start, oy + sl[0].start, ox + sl[1].stop, oy + sl[0].stop, *med))
    return out


def scan(read, h, w, lo, out):
    rows = []
    band = 512
    total = 0
    full = np.zeros((h, w), bool)
    for y0 in range(0, h, band):
        rgb = read(y0, min(y0 + band, h))
        full[y0:y0 + rgb.shape[0]] = violet_mask(rgb, lo)
    total = int(full.sum())
    lab, n = ndi.label(full, structure=np.ones((3, 3), bool))
    objs = ndi.find_objects(lab)
    for i, sl in enumerate(objs, 1):
        sub = lab[sl] == i
        y0, y1 = sl[0].start, sl[0].stop
        rgb = read(y0, y1)[:, sl[1]]
        ys, xs = np.nonzero(sub)
        med = np.median(rgb[sub], axis=0)
        rows.append((int(sub.sum()), sl[1].start + xs.mean(), y0 + ys.mean(), sl[1].start, y0, sl[1].stop, y1,
                     *med))
    rows.sort(key=lambda r: -r[0])
    with open(out, 'w') as f:
        f.write('# pixels %d components %d (>=9 px: %d, >=50 px: %d) level %.3f\n' % (
            total, len(rows), sum(r[0] >= 9 for r in rows), sum(r[0] >= 50 for r in rows), lo))
        f.write('size\tcx\tcy\tx0\ty0\tx1\ty1\tR\tG\tB\n')
        for r in rows:
            f.write('%d\t%.1f\t%.1f\t%d\t%d\t%d\t%d\t%.4f\t%.4f\t%.4f\n' % r)
    print(out, 'pixels', total, 'components', len(rows), '>=9px', sum(r[0] >= 9 for r in rows),
          '>=50px', sum(r[0] >= 50 for r in rows), 'largest', rows[:5])
    return full


def main():
    cmd = sys.argv[1]
    if cmd == 'master':
        import tifffile
        a = tifffile.memmap(sys.argv[2], mode='r')
        lo = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
        scan(lambda y0, y1: np.asarray(a[y0:y1]).astype(np.float32), a.shape[0], a.shape[1], lo, sys.argv[3])
    elif cmd == 'export':
        a = np.load(sys.argv[2], mmap_mode='r')
        lo = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
        scan(lambda y0, y1: pq_to_rel(np.asarray(a[y0:y1])) @ M2020_TO_709.T, a.shape[0], a.shape[1], lo,
             sys.argv[3])
    elif cmd == 'control':
        img = np.full((300, 300, 3), 0.05, np.float32)
        img[50:120, 50:120] = 6.7                     # white plateau
        img[70:80, 70:82] = [3.8, 2.8, 5.1]           # violet inside it: 120 px, must be found
        img[200:206, 200:206] = [0.6, 0.3, 0.7]       # a real violet glint under the level: must not
        img[230:236, 230:236] = [1.5, 1.4, 1.5]       # a near-neutral bright patch: must not
        t = 'C:/strehl-scratch/impl/qf-pinned/tables/violet-control.tsv'
        m = scan(lambda y0, y1: img[y0:y1], 300, 300, 1.0, t)
        ok = m[70:80, 70:82].all() and m.sum() == 120
        print('CONTROL', 'PASS' if ok else 'FAIL', int(m.sum()))


if __name__ == '__main__':
    main()
