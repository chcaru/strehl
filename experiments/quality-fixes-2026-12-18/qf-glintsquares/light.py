"""python light.py BASE_COUNTS.json ARM.tiff [ARM.tiff ...]
Does an arm move glint light or only lose the outline? Over the base's outlined glints: R, G, B sums in centred boxes
of 7, 15 and 31 px over the first arm's, and the glint's size: the median equivalent diameter of green over half its
peak. Smoothing moves light about, it makes none, so the wide boxes must agree while the 7 px one shows the outline."""
import json, pathlib, sys
import numpy as np, tifffile
L = [d for d in json.load(open(sys.argv[1]))['list']]
first = None
for f in sys.argv[2:]:
    m = np.nan_to_num(tifffile.imread(f)[..., :3], copy=False)
    row, size = [], []
    for h in (3, 7, 15):
        row.append(np.array([m[d['y'] - h:d['y'] + h + 1, d['x'] - h:d['x'] + h + 1].sum((0, 1)) for d in L]))
    for d in L:
        g = m[d['y'] - 9:d['y'] + 10, d['x'] - 9:d['x'] + 10, 1]
        size.append(2 * np.sqrt((g > g.max() / 2).sum() / np.pi))
    first = first or row
    print('%-22s' % pathlib.Path(f).parent.name, '; '.join('%d px R x%.3f G x%.3f B x%.3f' % (
        (2 * h + 1,) + tuple(a.sum(0) / b.sum(0))) for h, a, b in zip((3, 7, 15), row, first)), '; size %.2f px' % np.median(size), flush=True)
