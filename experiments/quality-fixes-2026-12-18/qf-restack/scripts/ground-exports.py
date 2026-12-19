"""Ground level in corner blocks of exported HDR AVIFs, and the newest export dates in a projects.json copy.

  python -I ground-exports.py <projects.json copy> <a.avif> [...]

Per file: the four 256 px corner blocks' mean luminance in nits (Rec.2020, PQ) and share of all-zero pixels.
A corner that holds subject reads high; the lowest corner is the ground's level. Control: a corner of a keyed
file reads 0.000 nits and 1.00 zero (the owner's keyed exports serve as the control).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv import pq_to_rel  # noqa: E402

Y2020 = np.array([0.2627, 0.6780, 0.0593])

proj = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
dates = []


def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == 'photo_exports' and isinstance(v, list):
                for e in v:
                    if isinstance(e, dict):
                        for kk in ('created', 'exported', 'time', 'written', 'at'):
                            if kk in e:
                                dates.append(str(e[kk]))
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)


walk(proj)
print('photo_exports entries with a date field: %d; newest five: %s' % (len(dates), sorted(dates)[-5:]))
import imagecodecs  # noqa: E402

for p in sys.argv[2:]:
    a = imagecodecs.avif_decode(pathlib.Path(p).read_bytes())
    H, W = a.shape[:2]
    cells = []
    for (y, x) in ((0, 0), (0, W - 256), (H - 256, 0), (H - 256, W - 256)):
        b = a[y:y + 256, x:x + 256]
        nits = (pq_to_rel(b) @ Y2020) * 203
        cells.append('%.3f nits %.2f zero' % (nits.mean(), float((b.max(-1) == 0).mean())))
    print('%s corners TL/TR/BL/BR: %s' % (pathlib.Path(p).name, ' | '.join(cells)), flush=True)
