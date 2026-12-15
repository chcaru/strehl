"""Round 2 review of site-sdr: light, mid, bright and chroma of today, round 1 and round 2 sizes, against
the area-reduced 10-bit export at each file's own grid (rv_measure's estimators and reference).

  python r2_measure.py OUT.json TAG...
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv_measure import S, area, dec, measures, read  # noqa: E402

ARMS = {'today': S / 'staging-old-p' / 'pairs', 'r1': S / 'staging-new-p' / 'pairs',
        'r2': S / 'round2' / 'staging-lin' / 'pairs'}


def main():
    out = {}
    for tag in sys.argv[2:]:
        code, top = read(S / 'dev' / tag / 'sdr.avif')
        full = dec(code.astype(np.float32) / top)
        black = (code.max(axis=2) == 0).astype(np.float32); del code
        row = {}
        for size in ('thumb', 'medium', 'large'):
            res = {}
            for arm, base in ARMS.items():
                a8 = read(next((base / tag).glob(f'{size}.*.avif')))[0]
                h, w = a8.shape[:2]
                ref = area(full, (w, h))
                g = np.asarray(Image.fromarray(black, 'F').resize((w, h), Image.BOX)) >= 0.9999
                res[arm] = measures(dec(a8.astype(np.float32) / 255), a8, ref, g)
            row[size] = res
            print(tag, size, {a: {k: round(v, 3) for k, v in r.items() if k in ('light', 'mid', 'bright', 'chroma')}
                              for a, r in res.items()}, flush=True)
        out[tag] = row
        del full
    pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
