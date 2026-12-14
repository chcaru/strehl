"""Lane p2-hits: the ground specks left after the hits, as islands on the keyed ground. Measures only.

    python -I islands.py <arm> [<x>,<y> ...]

On render/<arm>/key-on.tiff (16-bit sRGB, the desktop's default export): the islands, 8-connected sets of
pixels that show on an 8-bit display (some channel at code 1 or more; fainter 16-bit codes join the key's
kept discs to the subject through the ground and are not seen). The largest is the subject; every other island is listed with its pixel
count and bounding box, its brightest 8-bit code and channel, the 8-bit codes summed over it (how much light),
whether it is wholly surrounded by ground that shows black (not touching the picture's edge), and its distance to the
subject. Points given (x,y) say whether they lie in an island of their own or are joined to the subject.
"""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import specks  # noqa: E402

arm = sys.argv[1]
img = specks.load(arm)  # 8-bit codes as float, from 16-bit
H, W = img.shape[:2]
lit = img.max(axis=2) >= 0.5   # shows as 8-bit code 1 or more on an 8-bit display
lab, n = ndi.label(lit, structure=np.ones((3, 3)))
sizes = np.bincount(lab.ravel())
sizes[0] = 0
subject = int(np.argmax(sizes))
dist = ndi.distance_transform_edt(lab != subject)
objs = ndi.find_objects(lab)
print('%s: %d islands of lit pixels; the subject is island %d (%d px); every other island:' % (
    arm, n, subject, sizes[subject]))
rows = []
for i in range(1, n + 1):
    if i == subject:
        continue
    sl = objs[i - 1]
    m = lab[sl] == i
    sub = img[sl][m]
    edge = sl[0].start == 0 or sl[1].start == 0 or sl[0].stop == H or sl[1].stop == W
    yy, xx = np.nonzero(m)
    k = int(np.argmax(sub.max(axis=1)))
    y, x = sl[0].start + yy[k], sl[1].start + xx[k]
    rows.append((float(sub.max()), x, y, int(sizes[i]), sl[1].stop - sl[1].start, sl[0].stop - sl[0].start,
                 'RGB'[int(np.argmax(sub.max(axis=0)))], float(sub.sum()), not edge, float(dist[y, x])))
for r in sorted(rows, reverse=True):
    print('  peak (%5d, %5d): %4d px, box %2d x %2d, brightest code %5.1f (%s), summed codes %6.0f, '
          'surrounded by black: %s, %4.0f px from the subject' % (
              r[1], r[2], r[3], r[4], r[5], r[0], r[6], r[7], 'yes' if r[8] else 'no (edge)', r[9]))
for x, y in [tuple(int(v) for v in a.split(',')) for a in sys.argv[2:]]:
    i = int(lab[max(0, y - 2):y + 3, max(0, x - 2):x + 3].max())
    print('  point (%d, %d): %s' % (x, y, 'joined to the subject island (not an island of its own)' if i == subject
                                    else 'island %d' % i if i else 'keyed black'))
