"""Black-core glints: near-black components (max channel < 0.003 rel, 1-400 px) whose 2 px surrounding ring has a mean max channel over
0.5 rel (a hole inside a bright highlight). python -I holes.py <a.avif> [...]; prints count, pixels and the five
largest positions. Control: python -I holes.py --control."""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from atlas import pq_to_rel, load_avif, Y2020  # noqa: E402


def holes(y):
    dark = y < 0.003
    lab, n = ndi.label(dark)
    if n == 0:
        return []
    sizes = ndi.sum(np.ones_like(y), lab, index=np.arange(1, n + 1))
    keep = np.where((sizes >= 1) & (sizes <= 400))[0] + 1
    out = []
    objs = ndi.find_objects(lab)
    for k in keep:
        sl = objs[k - 1]
        s0 = slice(max(0, sl[0].start - 3), sl[0].stop + 3)
        s1 = slice(max(0, sl[1].start - 3), sl[1].stop + 3)
        m = lab[s0, s1] == k
        ring = ndi.binary_dilation(m, iterations=2) & ~m
        if ring.sum() and y[s0, s1][ring].mean() > 0.5:
            cy, cx = ndi.center_of_mass(m)
            out.append((int(m.sum()), int(s1.start + cx), int(s0.start + cy)))
    return out


if sys.argv[1] == '--control':
    y = np.zeros((200, 200), np.float32)
    y[50:70, 50:70] = 3.0
    y[58:61, 58:61] = 0.0  # planted hole
    y[120:140, 120:140] = 3.0  # clean glint
    y[10:20, 150:160] = 0.0  # dark patch on ground (not a hole: ring is dark)
    print('control: planted one 9 px hole ->', holes(y))
    sys.exit()
for p in sys.argv[1:]:
    code = load_avif(p)
    y = pq_to_rel(code).max(axis=2)
    h = holes(y)
    h.sort(reverse=True)
    print(pathlib.Path(p).name, 'holes', len(h), 'pixels', sum(t[0] for t in h), 'largest', h[:5], flush=True)
