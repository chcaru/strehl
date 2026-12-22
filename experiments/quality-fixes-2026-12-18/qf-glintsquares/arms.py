"""python arms.py BASE_COUNTS.json OUT.png ARM.tiff [ARM.tiff ...]
Per arm: how many glints it outlines over the whole frame (detect.py), how many of the base's outlined glints are still
outlined (a box within 3 px of the same place), the median rim height left at the base's boxes in the base's channel
(the weakest side's mean height, best of the boxes within 1 px), and the glints' brightness: the median over the base's
glints of the arm's peak over the first arm's, and of the 7 x 7 px sum. OUT.png: 48 px at x5 round places 1, 2, 3 and
the base's five worst, one column per arm. Writes OUT.png.txt."""
import json, pathlib, sys
import numpy as np, tifffile
from PIL import Image
from crop import show
from detect import detect, heights, root
L = json.load(open(sys.argv[1]))['list']
at = [(3185, 4540), (2278, 4366), (2280, 4460)] if 'n11' in sys.argv[1] else []
at += [(d['x'], d['y']) for d in sorted(L, key=lambda d: -d['score'])[:8 - len(at)]]
cols, out, first = [], [], None


def rim(h, v, b):
    best = -1
    x, y, w, k = b
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            X, Y = x + dx, y + dy
            best = max(best, min(h[Y, X + 1:X + w - 1].mean(), h[Y + k - 1, X + 1:X + w - 1].mean(),
                                 v[Y + 1:Y + k - 1, X].mean(), v[Y + 1:Y + k - 1, X + w - 1].mean()))
    return best


for f in sys.argv[3:]:
    m = np.nan_to_num(tifffile.imread(f)[..., :3], copy=False)
    F, n = detect(m)
    same = sum(any(abs(d['x'] - e['x']) <= 3 and abs(d['y'] - e['y']) <= 3 for e in F) for d in L)
    r = []
    for d in L:
        x, y, w, k = d['box']
        crop = m[y - 6:y + k + 6, x - 6:x + w + 6, 'RGB'.index(d['channel'])]
        r.append(rim(*heights(root(crop)), (6, 6, w, k)))
    pk = np.array([m[d['y'] - 3:d['y'] + 4, d['x'] - 3:d['x'] + 4].max((0, 1)).max() for d in L])
    su = np.array([m[d['y'] - 3:d['y'] + 4, d['x'] - 3:d['x'] + 4].sum((0, 1)) for d in L])
    first = first or (pk, su)
    out.append('%-22s glints %5d outlined %4d; of the base\'s %d still outlined %3d; rim height there median %+.3f; '
               'peak x%.3f; light in 7 x 7 R x%.3f G x%.3f B x%.3f' % (
                   (pathlib.Path(f).parent.name, n, len(F), len(L), same, np.median(r), np.median(pk / first[0]))
                   + tuple(su.sum(0) / first[1].sum(0))))
    print(out[-1], flush=True)
    cols.append(np.concatenate([np.pad(show(m[y - 24:y + 24, x - 24:x + 24], 1.0).repeat(5, 0).repeat(5, 1),
                                       ((0, 4), (0, 4), (0, 0)), constant_values=128) for x, y in at], 0))
Image.fromarray(np.concatenate(cols, 1)).save(sys.argv[2])
open(sys.argv[2] + '.txt', 'w', newline='\n').write('columns, left to right; rows: %s\n' % at + '\n'.join(out) + '\n')
