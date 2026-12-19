"""Black pits inside bright colour, the review's own counter (written apart from the lane's holes.py).

  python -I pits.py <a.avif|a.npy> [...]      python -I pits.py --control

A pit: a connected set of pixels (8-connected, 1 to 400 px) whose brightest channel is under 0.002 of
reference white (0.4 nits), entirely enclosed: every pixel of its one-pixel outer ring has a brightest channel
over 0.25 of reference white (51 nits). Stricter than the lane's ring mean (every ring pixel bright, not the
average), so a dark gap that opens onto darker surroundings is not counted.
Fooled by: a real dark pore fully inside a bright area (counted), and a pit touching dark ground (missed).
"""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv import pq_to_rel  # noqa: E402


def count(rel):
    mx = rel.max(-1)
    dark = mx < 0.002
    bright = mx > 0.25
    lab, n = ndi.label(dark, structure=np.ones((3, 3)))
    if n == 0:
        return 0, 0, 0
    sizes = ndi.sum(np.ones_like(mx), lab, index=np.arange(1, n + 1))
    objs = ndi.find_objects(lab)
    found, px, largest = 0, 0, 0
    for k, sl in enumerate(objs, start=1):
        s = int(sizes[k - 1])
        if s > 400:
            continue
        y0, y1 = max(sl[0].start - 1, 0), min(sl[0].stop + 1, mx.shape[0])
        x0, x1 = max(sl[1].start - 1, 0), min(sl[1].stop + 1, mx.shape[1])
        sub = lab[y0:y1, x0:x1] == k
        ring = ndi.binary_dilation(sub, structure=np.ones((3, 3))) & ~sub
        if ring.sum() and bright[y0:y1, x0:x1][ring].all():
            found += 1
            px += s
            largest = max(largest, s)
    return found, px, largest


def load(p):
    if p.endswith('.npy'):
        return np.load(p, mmap_mode='r')
    import imagecodecs
    return imagecodecs.avif_decode(pathlib.Path(p).read_bytes())


if sys.argv[1] == '--control':
    rel = np.full((200, 200, 3), 0.0005, np.float32)
    rel[50:150, 50:150] = [0.1, 0.2, 1.5]          # a bright blue glint
    rel[90:93, 90:93] = 0.0                         # planted 9 px pit inside it
    rel[120, 30:170] = 0.0                          # a 1 px dark line crossing the glint, open at both ends
    print('control: planted 9 px pit inside a glint and a dark line open to the ground ->', count(rel),
          '(expect 1 pit, 9 px)')
    rel2 = rel.copy()
    rel2[70:72, 130:132] = 0.0                      # a real 4 px dark pore inside the glint
    print('fooling input: the same plus a real 4 px dark pore ->', count(rel2), '(counted: the blind spot)')
    sys.exit()
for p in sys.argv[1:]:
    a = load(p)
    tot = [0, 0, 0]
    for y in range(0, a.shape[0], 1024):
        f, px, lg = count(pq_to_rel(np.asarray(a[max(y - 8, 0):y + 1024 + 8])))
        tot[0] += f
        tot[1] += px
        tot[2] = max(tot[2], lg)
    print('%s pits %d pixels %d largest %d (strips of 1024 rows with 8 rows overlap; a pit on an overlap can '
          'count twice)' % (pathlib.Path(p).name, *tot), flush=True)
